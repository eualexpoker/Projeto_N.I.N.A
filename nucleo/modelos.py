from pydantic import BaseModel
from typing import Optional, Any
from nucleo.gerenciador_estado import ModoVisao

class PayloadEvento(BaseModel):
    """Modelo base para todos os payloads do barramento"""
    origem: str
    dados: Optional[Any] = None

class MudancaModoPayload(PayloadEvento):
    """Payload específico para mudança de modo de visão"""
    novo_modo: ModoVisao
