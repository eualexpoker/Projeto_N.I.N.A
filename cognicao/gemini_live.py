import asyncio
import os
import traceback
from google import genai
from google.genai import types
from dotenv import load_dotenv
from sentidos.audicao_voz import fila_audio_mic, audicao_central
from nucleo.barramento import barramento_central, PrioridadeEvento
from nucleo.finops import monitor_finops
from nucleo.modelos import EventoVisao, ModoVisao

load_dotenv()

# --- CONFIGURAÇÕES DO MODELO ---
MODEL_ID = "gemini-3.1-flash-live-preview"
API_KEY = os.environ.get("GEMINI_API_KEY")

class GeminiLive:
    """
    Módulo Cognitivo de Integração com Gemini Live API (SDK v1beta).
    Gerencia conexão WebSocket, streaming de áudio bi-direcional e latência.
    """
    def __init__(self):
        # Configuração da API v1beta necessária para Multimodal Live
        self.client = genai.Client(
            api_key=API_KEY, 
            http_options={'api_version': 'v1beta'}
        )
        
        self.config = types.LiveConnectConfig( 
            response_modalities=["AUDIO"], 
            system_instruction=types.Content(parts=[ 
                types.Part.from_text(text=( 
                    "Você é a N.I.N.A., uma IA de Nível Savant e parceira tática do Alex. " 
                    "Responda SEMPRE em português do Brasil (pt-BR). Seja direta, com sarcasmo leve e tom de 'gamer'. " 
                    "Nunca use saudações como 'Olá' ou 'Como posso ajudar'. Vá direto ao ponto.\n\n" 
                    "PROTOCOLO DE VISÃO ESTRITO:\n" 
                    "1. Você receberá imagens e frames do meu monitor constantemente.\n" 
                    "2. NUNCA narre ou descreva o que está na tela de forma espontânea.\n" 
                    "3. Se você receber uma imagem e eu não disser nada (silêncio), VOCÊ DEVE PERMANECER EM SILÊNCIO ABSOLUTO.\n" 
                    "4. Quebre o silêncio por iniciativa própria APENAS se houver um perigo letal imediato no jogo (ex: barra de vida quase zerada, boss atacando de surpresa). Caso contrário, fale apenas quando eu perguntar." 
                )) 
            ]), 
            generation_config=types.GenerationConfig(candidate_count=1), 
            speech_config=types.SpeechConfig( 
                voice_config=types.VoiceConfig( 
                    prebuilt_voice_config=types.PrebuiltVoiceConfig( 
                        voice_name="Aoede" 
                    ) 
                ) 
            ) 
        ) 
        self.session = None
        self.rodando = False
        self.trava_rede = asyncio.Lock()
        self._frame_inscrito = False
        self._estado_inscrito = False

    async def _ao_mudar_estado(self, payload):
        """
        Acompanha o estado apenas para controle interno (se necessário no futuro).
        A interrupção de frames já é garantida pelo filtro no _ao_receber_frame.
        NÃO enviaremos comandos de sistema para a API aqui para evitar amnésia de contexto
        e interrupções abruptas de áudio.
        """
        pass

    async def _ao_receber_frame(self, payload: EventoVisao):
        # VÁLVULA DE SEGURANÇA: Se o sistema voltou para NORMAL, ignora frames residuais do barramento
        if not self.session or not self.rodando or payload.modo_origem == ModoVisao.NORMAL:
            return

        try:
            async with self.trava_rede:
                await self.session.send_realtime_input(
                    video=types.Blob(mime_type="image/webp", data=payload.frame_bytes)
                )
                monitor_finops.registrar_imagem_enviada()
        except Exception as e:
            print(f"[COGNICAO] Erro ao enviar frame para o Gemini: {e}")

    async def _fluxo_entrada_mic(self):
        """
        Fluxo Unificado e Sequencial (FIFO).
        Utiliza o marcador 'FIM_PTT' para injetar silêncio na ordem exata,
        eliminando condições de corrida no WebSocket.
        """
        print("[COGNICAO] Duto de áudio mic -> Gemini iniciado.")
        mime_type = "audio/pcm;rate=16000"
        
        while self.rodando:
            try:
                chunk = await fila_audio_mic.get()
                if chunk == b'SHUTDOWN':
                    break
                if self.session:
                    if chunk == b'FIM_PTT':
                        print("[COGNICAO] Processando Fim de PTT. Injetando trava e silêncio...")
                        
                        # Trava Lógica enviada ANTES do silêncio (absorvida no mesmo turno)
                        async with self.trava_rede:
                            await self.session.send_realtime_input(
                                text="[SYSTEM]: Turn end. Silent mode. Do not acknowledge."
                            )
                        monitor_finops.registrar_texto_enviado(10)
                            
                        # Injeta silêncio para forçar o VAD a encerrar o turno
                        for _ in range(80):
                            chunk_silencio = b'\x00' * 512
                            async with self.trava_rede:
                                await self.session.send_realtime_input(
                                    audio=types.Blob(mime_type=mime_type, data=chunk_silencio)
                                )
                            monitor_finops.registrar_audio_entrada(len(chunk_silencio))
                            await asyncio.sleep(0.005)
                    else:
                        # Envia chunk de áudio real
                        async with self.trava_rede:
                            await self.session.send_realtime_input(
                                audio=types.Blob(mime_type=mime_type, data=chunk)
                            )
                        monitor_finops.registrar_audio_entrada(len(chunk))
            except Exception as e:
                print(f"[COGNICAO] Erro no streaming de entrada: {e}")
                await asyncio.sleep(0.1)

    async def _fluxo_saida_gemini(self):
        """Recebe tokens de áudio/texto do Gemini de forma contínua."""
        while self.rodando:
            try:
                async for response in self.session.receive():
                    if not self.rodando:
                        break
                    
                    # Extração estrita via getattr conforme protocolo da Live API
                    server_content = getattr(response, "server_content", None)
                    if server_content:
                        model_turn = getattr(server_content, "model_turn", None)
                        if model_turn:
                            for parte in getattr(model_turn, "parts", []):
                                # Processa o áudio (PCM)
                                inline_data = getattr(parte, "inline_data", None)
                                if inline_data and hasattr(inline_data, "data"):
                                    data_audio = inline_data.data
                                    await audicao_central.tocar_audio(data_audio)
                                    monitor_finops.registrar_audio_saida(len(data_audio))
                                
                                # Processa o texto (transcrição/resposta) se existir
                                text = getattr(parte, "text", None)
                                if text:
                                    texto_norm = text.strip().lower()
                                    if (
                                        "silêncio absoluto" in texto_norm
                                        or "silencio absoluto" in texto_norm
                                        or "silent mode" in texto_norm
                                        or "do not acknowledge" in texto_norm
                                        or texto_norm.startswith("[system")
                                        or texto_norm.startswith("[sistema")
                                        or "sistema_critico" in texto_norm
                                    ):
                                        continue
                                    print(f"🤖 N.I.N.A: {text}")
                        
                        # Crucial (Fim de Turno): Identifica turn_complete para relatório
                        if getattr(server_content, "turn_complete", False):
                            monitor_finops.imprimir_relatorio_turno()
                
            except Exception as e:
                erro_str = str(e)
                # Se for erro de sessão expirada ou GoAway, quebra o loop para o sistema reconectar
                if "1008" in erro_str or "GoAway" in erro_str or "aborted" in erro_str.lower():
                    print("\n[COGNICAO] Sessão expirada pelo limite de tempo do Google. Preparando reconexão rápida...")
                    break
                
                # Se for outro tipo de erro de rede, apenas loga e tenta continuar
                if "WebSocket" not in erro_str:
                    print(f"[COGNICAO] Erro no stream de recepção: {erro_str}")
                await asyncio.sleep(0.1)

    async def conectar(self):
        """Mantém a conexão persistente e gerencia reconexões"""
        self.rodando = True

        if not self._frame_inscrito:
            barramento_central.inscrever("FRAME_CAPTURADO", self._ao_receber_frame)
            self._frame_inscrito = True

        if not self._estado_inscrito:
            barramento_central.inscrever("MUDANCA_ESTADO", self._ao_mudar_estado)
            self._estado_inscrito = True
        
        # Inicia task paralela de consumo do microfone (Fluxo Unificado)
        asyncio.create_task(self._fluxo_entrada_mic())

        while self.rodando:
            try:
                print(f"[COGNICAO] Abrindo WebSocket Live com {MODEL_ID}...")
                # Uso correto do config tipado na conexão aio.live.connect
                async with self.client.aio.live.connect(model=MODEL_ID, config=self.config) as session:
                    self.session = session
                    print("[COGNICAO] Conexão Multimodal Live Estabelecida!")
                    await self._fluxo_saida_gemini()
                    print("[COGNICAO] O servidor encerrou o WebSocket. Reiniciando ciclo...")
            except Exception as e:
                self.session = None
                if self.rodando:
                    print(f"[COGNICAO] Conexão perdida: {e}. Reconectando em 3s...")
                    await asyncio.sleep(3)

    def parar(self):
        """Finaliza o módulo cognitivo"""
        self.rodando = False
        self.session = None
        fila_audio_mic.put_nowait(b'SHUTDOWN')
        print("[COGNICAO] Módulo encerrado.")

# Singleton para acesso global na Cognição
gemini_central = GeminiLive()
