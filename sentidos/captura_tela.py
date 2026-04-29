import asyncio
import io

import mss
from PIL import Image

from nucleo.barramento import BarramentoEventos, PrioridadeEvento
from nucleo.modelos import EventoVisao, ModoVisao


class MotorVisaoTela:
    def __init__(self, barramento: BarramentoEventos):
        self.barramento = barramento
        self.modo_atual = ModoVisao.NORMAL
        self.rodando = False
        self.monitor_idx = 1

    def iniciar(self):
        self.barramento.inscrever("MUDANCA_ESTADO", self._ao_mudar_estado)
        self.barramento.inscrever("PEDIDO_CAPTURA_DEMANDA", self._ao_pedido_captura)
        self.rodando = True
        asyncio.create_task(self._loop_aguia())
        print("[Visão] Motor de Captura inicializado e aguardando ordens.")

    def parar(self):
        self.rodando = False
        print("[VISAO] Motor encerrado.")

    def _captura_sincrona(self, alta_qualidade: bool) -> bytes:
        with mss.mss() as sct:
            monitor = sct.monitors[self.monitor_idx]
            sct_img = sct.grab(monitor)

            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            if not alta_qualidade:
                img.thumbnail((1280, 720))

            img_byte_arr = io.BytesIO()
            qualidade = 100 if alta_qualidade else 80
            img.save(img_byte_arr, format="WEBP", quality=qualidade)
            return img_byte_arr.getvalue()

    async def _ao_mudar_estado(self, payload):
        novo_modo = None
        if isinstance(payload, dict) and "novo_modo" in payload:
            novo_modo = payload["novo_modo"]
        elif hasattr(payload, "novo_modo"):
            novo_modo = getattr(payload, "novo_modo")

        if novo_modo is None:
            return

        if isinstance(novo_modo, ModoVisao):
            self.modo_atual = novo_modo
            return

        if hasattr(novo_modo, "name"):
            try:
                self.modo_atual = ModoVisao[novo_modo.name]
                return
            except Exception as e:
                print(f"[VISAO] Erro ao ler estado: {e}")

        if isinstance(novo_modo, str):
            try:
                self.modo_atual = ModoVisao[novo_modo]
                return
            except Exception as e:
                print(f"[VISAO] Erro ao ler estado: {e}")

        if isinstance(novo_modo, int):
            try:
                self.modo_atual = ModoVisao(novo_modo)
            except Exception as e:
                print(f"[VISAO] Erro ao ler estado: {e}")

    async def capturar_sob_demanda(self):
        try:
            frame_bytes = await self.barramento.executar_em_thread(self._captura_sincrona, True)
            evento = EventoVisao(frame_bytes=frame_bytes, modo_origem=self.modo_atual, alta_qualidade=True)
            await self.barramento.publicar(PrioridadeEvento.COMMAND, "FRAME_CAPTURADO", evento)
        except Exception as e:
            print(f"[Visão] Erro na captura sob demanda: {e}")

    async def _ao_pedido_captura(self, payload):
        await self.capturar_sob_demanda()

    async def _loop_aguia(self):
        while self.rodando:
            if self.modo_atual == ModoVisao.GAME_AGUIA:
                try:
                    frame_bytes = await self.barramento.executar_em_thread(self._captura_sincrona, False)
                    evento = EventoVisao(frame_bytes=frame_bytes, modo_origem=self.modo_atual, alta_qualidade=False)
                    await self.barramento.publicar(PrioridadeEvento.CHATTER, "FRAME_CAPTURADO", evento)
                except Exception as e:
                    print(f"[Visão] Erro no loop Águia: {e}")

                await asyncio.sleep(5)
            else:
                await asyncio.sleep(1)
