import time
from enum import IntEnum
from typing import Any, Optional

from pydantic import BaseModel, Field

class ModoVisao(IntEnum):
    NORMAL = 1
    GAME_NORMAL = 2
    GAME_AGUIA = 3

class EventoVisao(BaseModel):
    frame_bytes: bytes
    modo_origem: ModoVisao
    timestamp: float = Field(default_factory=time.time)
    alta_qualidade: bool = False

class PayloadEvento(BaseModel):
    """Modelo base para todos os payloads do barramento"""
    origem: str
    dados: Optional[Any] = None

class MudancaModoPayload(PayloadEvento):
    """Payload específico para mudança de modo de visão"""
    novo_modo: ModoVisao
