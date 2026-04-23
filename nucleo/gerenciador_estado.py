from enum import Enum 
import asyncio 
from nucleo.barramento import barramento_central, PrioridadeEvento 
 
class ModoVisao(Enum): 
    NORMAL = "NORMAL" 
    GAME_NORMAL = "GAME_NORMAL" 
    GAME_AGUIA = "GAME_AGUIA" 
 
class GerenciadorEstado: 
    def __init__(self): 
        self.modo_atual = ModoVisao.NORMAL 
 
    async def alterar_modo(self, novo_modo: ModoVisao): 
        if self.modo_atual != novo_modo: 
            self.modo_atual = novo_modo 
            print(f"[ESTADO] Modo alterado para: {self.modo_atual.value}") 
            await barramento_central.publicar( 
                prioridade=PrioridadeEvento.COMMAND, 
                topico="MUDANCA_ESTADO", 
                payload={"novo_modo": self.modo_atual} 
            ) 
 
estado_central = GerenciadorEstado() 
