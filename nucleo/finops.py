import asyncio
import json
import urllib.request
from typing import Optional

class MonitorFinanceiro:
    """
    Monitor de Telemetria de Custos e Tokens (FinOps).
    Calcula determinística baseada no tempo de áudio e cotação do dólar em tempo real.
    """
    
    # Constantes de Preço Oficiais (Gemini 3.1 Flash Live - Áudio)
    CUSTO_INPUT_AUDIO_MILHAO = 3.00
    CUSTO_OUTPUT_AUDIO_MILHAO = 12.00
    
    def __init__(self):
        self.cotacao_dolar: float = 5.0  # Valor fallback
        self.tokens_entrada: float = 0.0
        self.tokens_saida: float = 0.0
        
        # Tokens do turno atual (segregados para cálculo preciso)
        self.tokens_turno_entrada: float = 0.0
        self.tokens_turno_saida: float = 0.0
        
        # Taxas de amostragem conforme configurado no sistema
        # Entrada: 16000Hz 16-bit Mono = 32000 bytes/s
        self.bytes_por_segundo_entrada = 32000
        # Saída: 24000Hz 16-bit Mono = 48000 bytes/s
        self.bytes_por_segundo_saida = 48000
        # Tokens por segundo (Documentação Google: Áudio = 32 tokens/s)
        self.tokens_por_segundo = 32

    async def iniciar(self):
        """Busca a cotação do dólar em tempo real sem bloquear o loop."""
        print("[FINOPS] Buscando cotação do dólar...")
        try:
            def fetch_quote():
                url = "https://economia.awesomeapi.com.br/last/USD-BRL"
                with urllib.request.urlopen(url) as response:
                    data = json.loads(response.read().decode())
                    return float(data["USDBRL"]["bid"])
            
            self.cotacao_dolar = await asyncio.to_thread(fetch_quote)
            print(f"[FINOPS] Cotação atual: R$ {self.cotacao_dolar:.4f}")
        except Exception as e:
            print(f"[FINOPS] Erro ao buscar cotação: {e}. Usando fallback R$ 5.00")

    def registrar_audio_entrada(self, bytes_length: int):
        """Calcula tokens de entrada baseado no tamanho do chunk de áudio."""
        segundos = bytes_length / self.bytes_por_segundo_entrada
        tokens = segundos * self.tokens_por_segundo
        self.tokens_entrada += tokens
        self.tokens_turno_entrada += tokens

    def registrar_audio_saida(self, bytes_length: int):
        """Calcula tokens de saída baseado no tamanho do chunk de áudio."""
        segundos = bytes_length / self.bytes_por_segundo_saida
        tokens = segundos * self.tokens_por_segundo
        self.tokens_saida += tokens
        self.tokens_turno_saida += tokens

    def _calcular_custos(self, tokens_ent: float, tokens_sai: float) -> tuple[float, float, float]:
        """Calcula custos segregados: (entrada_usd, saida_usd, total_brl)."""
        custo_ent_usd = (tokens_ent / 1_000_000) * self.CUSTO_INPUT_AUDIO_MILHAO
        custo_sai_usd = (tokens_sai / 1_000_000) * self.CUSTO_OUTPUT_AUDIO_MILHAO
        custo_total_brl = (custo_ent_usd + custo_sai_usd) * self.cotacao_dolar
        return custo_ent_usd, custo_sai_usd, custo_total_brl

    def imprimir_relatorio_turno(self):
        """Exibe o consumo do turno atual de forma limpa."""
        _, _, custo_brl = self._calcular_custos(self.tokens_turno_entrada, self.tokens_turno_saida)
        tokens_total_turno = self.tokens_turno_entrada + self.tokens_turno_saida
        
        # Cor amarela/verde clara via ANSI
        print(f"\033[93m[FINOPS] Turno finalizado | Tokens: {int(tokens_total_turno)} | Custo Est.: R$ {custo_brl:.6f}\033[0m")
        
        # Reseta contadores do turno
        self.tokens_turno_entrada = 0.0
        self.tokens_turno_saida = 0.0

    def imprimir_extrato_final(self):
        total_tokens = self.tokens_entrada + self.tokens_saida
        custo_usd = (self.tokens_entrada / 1_000_000) * self.CUSTO_INPUT_AUDIO_MILHAO + (self.tokens_saida / 1_000_000) * self.CUSTO_OUTPUT_AUDIO_MILHAO
        custo_brl = custo_usd * self.cotacao_dolar

        print("\n=============================================")
        print("======== EXTRATO DE CONSUMO N.I.N.A. ========")
        print("=============================================")
        print(f" Tokens Entrada:                   {int(self.tokens_entrada):>9}")
        print(f" Tokens Saída:                     {int(self.tokens_saida):>9}")
        print(f" Total de Tokens:                  {int(total_tokens):>9}")
        print("---------------------------------------------")
        print(f" Cotação USD/BRL:   R$             {self.cotacao_dolar:>9.4f}")
        print(f" Custo Total Sessão: R$            {custo_brl:>9.6f}")
        print("=============================================\n")

# Singleton para acesso global
monitor_finops = MonitorFinanceiro()
