import asyncio 
import threading
from nucleo.barramento import barramento_central, PrioridadeEvento 
from nucleo.modelos import ModoVisao 
 
class GerenciadorEstado: 
    def __init__(self): 
        self.modo_atual = ModoVisao.NORMAL 
        self.lock_estado = threading.Lock()

    def obter_modo_atual(self) -> ModoVisao:
        with self.lock_estado:
            return self.modo_atual 
 
    async def alterar_modo(self, novo_modo: ModoVisao): 
        mudou = False
        with self.lock_estado:
            if self.modo_atual != novo_modo:
                self.modo_atual = novo_modo
                mudou = True

        if mudou:
            print(f"[ESTADO] Modo alterado para: {novo_modo.name}") 
            await barramento_central.publicar( 
                prioridade=PrioridadeEvento.COMMAND, 
                topico="MUDANCA_ESTADO", 
                payload={"novo_modo": novo_modo} 
            ) 
 
estado_central = GerenciadorEstado() 
