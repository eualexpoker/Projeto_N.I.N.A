import asyncio
import threading
import pyaudio
from pynput import keyboard, mouse
from typing import Optional, Callable
from nucleo.barramento import barramento_central, PrioridadeEvento
from nucleo.gerenciador_estado import ModoVisao, estado_central
from nucleo.modelos import MudancaModoPayload, PayloadEvento

# --- CONFIGURAÇÕES GLOBAIS DE ÁUDIO ---
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE_MIC = 16000
RATE_SPK = 24000
CHUNK = 512

# Duto direto de áudio para a Cognição (Isolado do Barramento)
fila_audio_mic: asyncio.Queue[bytes] = asyncio.Queue()

class AudicaoVoz:
    """
    Módulo Sensor de Audição e Entrada.
    Responsável por capturar áudio bruto e eventos de periféricos sem processamento cognitivo.
    """
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        self.ptt_pressionado = False
        self.ptt_ativo = False # Controle para evitar disparos fantasmas no boot
        self.lock_ptt = threading.Lock()
        self.stream_mic: Optional[pyaudio.Stream] = None
        self.stream_spk: Optional[pyaudio.Stream] = None
        
        # Referência ao loop principal para thread-safety
        self.main_loop: Optional[asyncio.AbstractEventLoop] = None
        
        # Listeners de Hardware (Síncronos por natureza)
        self.kb_listener: Optional[keyboard.Listener] = None
        self.ms_listener: Optional[mouse.Listener] = None

    def _publicar_mudanca_modo(self, modo: ModoVisao):
        """Helper para disparar mudança de modo via Pydantic"""
        if not self.main_loop: return
        
        payload = MudancaModoPayload(origem="teclado", novo_modo=modo)
        asyncio.run_coroutine_threadsafe(
            estado_central.alterar_modo(modo), self.main_loop
        )

    def _on_press(self, key):
        """Callback do Teclado (Executado em Thread própria do pynput)"""
        try:
            if key == keyboard.Key.f9:
                self._publicar_mudanca_modo(ModoVisao.NORMAL)
            elif key == keyboard.Key.f10:
                self._publicar_mudanca_modo(ModoVisao.GAME_NORMAL)
            elif key == keyboard.Key.f11:
                self._publicar_mudanca_modo(ModoVisao.GAME_AGUIA)
        except Exception as e:
            print(f"[AUDICAO] Erro no teclado: {e}")

    def _on_click(self, x, y, button, pressed):
        """Callback do Mouse (Executado em Thread própria do pynput)"""
        if button != mouse.Button.middle:
            return

        with self.lock_ptt:
            self.ptt_pressionado = pressed

            if not self.main_loop:
                return

            # Lógica de segurança para evitar disparo de PTT_LIBERADO fantasma no boot
            if pressed:
                self.ptt_ativo = True
                topico = "PTT_INICIADO"

                if estado_central.obter_modo_atual() == ModoVisao.GAME_NORMAL:
                    payload_captura = PayloadEvento(origem="mouse_middle", dados={"motivo": "ptt_iniciado"})
                    asyncio.run_coroutine_threadsafe(
                        barramento_central.publicar(
                            PrioridadeEvento.COMMAND,
                            "PEDIDO_CAPTURA_DEMANDA",
                            payload_captura,
                        ),
                        self.main_loop,
                    )
            else:
                if not self.ptt_ativo:
                    return
                self.ptt_ativo = False
                topico = "PTT_LIBERADO"

                asyncio.run_coroutine_threadsafe(
                    fila_audio_mic.put(b'FIM_PTT'), self.main_loop
                )

            payload = PayloadEvento(origem="mouse_middle", dados={"estado": pressed})

            asyncio.run_coroutine_threadsafe(
                barramento_central.publicar(PrioridadeEvento.COMMAND, topico, payload),
                self.main_loop
            )

    async def iniciar(self):
        """Inicializa streams de áudio e listeners de hardware"""
        print("[AUDICAO] Inicializando periféricos e áudio...")
        
        # Captura o loop principal para uso nos callbacks de thread
        self.main_loop = asyncio.get_running_loop()

        # 1. Configura Saída de Áudio (Speaker)
        self.stream_spk = self.pa.open(
            format=FORMAT, channels=CHANNELS, rate=RATE_SPK, output=True
        )

        # 2. Inicia Listeners de Entrada em Threads Paralelas
        self.kb_listener = keyboard.Listener(on_press=self._on_press)
        self.ms_listener = mouse.Listener(on_click=self._on_click)
        self.kb_listener.start()
        self.ms_listener.start()

        # 3. Inicia Captura de Microfone (Isolada em Thread)
        asyncio.create_task(self._loop_mic())

    async def _loop_mic(self):
        """Loop de captura de áudio. Usa run_in_executor para não bloquear o Event Loop."""
        self.stream_mic = self.pa.open(
            format=FORMAT, channels=CHANNELS, rate=RATE_MIC, input=True,
            frames_per_buffer=CHUNK
        )
        
        loop = asyncio.get_running_loop()
        
        try:
            while self.stream_mic and self.stream_mic.is_active():
                # Leitura bloqueante do PyAudio delegada para thread pool
                data = await loop.run_in_executor(None, self.stream_mic.read, CHUNK, False)
                
                # Só encaminha para o duto se o PTT estiver ativo
                with self.lock_ptt:
                    ativo = self.ptt_pressionado
                if ativo:
                    await fila_audio_mic.put(data)
        except Exception as e:
            if "Stream not open" not in str(e) and "closed" not in str(e).lower():
                print(f"[AUDICAO] Erro no loop do microfone: {e}")

    async def tocar_audio(self, pcm_bytes: bytes):
        """Interface para tocar áudio recebido da Cognição"""
        if self.stream_spk:
            loop = asyncio.get_running_loop()
            # Escrita bloqueante delegada para thread pool
            await loop.run_in_executor(None, self.stream_spk.write, pcm_bytes)

    def parar(self):
        """Liberação graciosa de recursos"""
        if self.kb_listener: self.kb_listener.stop()
        if self.ms_listener: self.ms_listener.stop()
        if self.stream_mic:
            self.stream_mic.stop_stream()
            self.stream_mic.close()
        if self.stream_spk:
            self.stream_spk.stop_stream()
            self.stream_spk.close()
        self.pa.terminate()
        print("[AUDICAO] Recursos liberados.")

# Singleton para acesso global nos Sentidos
audicao_central = AudicaoVoz()
