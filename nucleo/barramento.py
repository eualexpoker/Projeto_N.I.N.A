import asyncio 
from enum import IntEnum 
from dataclasses import dataclass, field 
from typing import Any, Callable, Dict, List 
from concurrent.futures import ThreadPoolExecutor 
 
class PrioridadeEvento(IntEnum): 
    SHUTDOWN = -1
    CRITICAL = 0  # Reflexos, detecção de dano (fura a fila e interrompe) 
    COMMAND = 1   # Ações solicitadas pelo usuário 
    CHATTER = 2   # Falas secundárias e tarefas de background 
 
@dataclass(order=True) 
class Evento: 
    prioridade: PrioridadeEvento 
    topico: str = field(compare=False) 
    payload: Any = field(compare=False) 
 
class BarramentoEventos: 
    def __init__(self): 
        self._fila = asyncio.PriorityQueue() 
        self._inscritos: Dict[str, List[Callable]] = {} 
        self._executor_global = ThreadPoolExecutor(max_workers=4) 
        self._rodando = False 
 
    def inscrever(self, topico: str, callback: Callable): 
        if topico not in self._inscritos: 
            self._inscritos[topico] = [] 
        self._inscritos[topico].append(callback) 
 
    async def publicar(self, prioridade: PrioridadeEvento, topico: str, payload: Any): 
        evento = Evento(prioridade=prioridade, topico=topico, payload=payload) 
        await self._fila.put(evento) 
 
    def executar_em_thread(self, func: Callable, *args): 
        """Despacha tarefas bloqueantes para não matar o Event Loop""" 
        return asyncio.get_event_loop().run_in_executor(self._executor_global, func, *args) 
 
    async def _processar_eventos(self): 
        self._rodando = True 
        while self._rodando: 
            evento = await self._fila.get() 
            if evento.prioridade == PrioridadeEvento.SHUTDOWN: 
                self._fila.task_done() 
                break 
            if evento.topico in self._inscritos: 
                for callback in self._inscritos[evento.topico]: 
                    # Se for corrotina aguarda, senão despacha assincronamente 
                    if asyncio.iscoroutinefunction(callback): 
                        asyncio.create_task(callback(evento.payload)) 
                    else: 
                        asyncio.get_event_loop().call_soon(callback, evento.payload) 
            self._fila.task_done() 
 
    async def iniciar(self): 
        asyncio.create_task(self._processar_eventos()) 
 
    def parar(self): 
        self._rodando = False 
        self._fila.put_nowait(Evento(prioridade=PrioridadeEvento.SHUTDOWN, topico="SHUTDOWN", payload=None))
        self._executor_global.shutdown(wait=False) 
 
# Instância Singleton para uso em todo o projeto 
barramento_central = BarramentoEventos() 
