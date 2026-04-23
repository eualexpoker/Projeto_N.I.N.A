import asyncio
from nucleo.barramento import barramento_central, PrioridadeEvento
from nucleo.gerenciador_estado import estado_central, ModoVisao

async def modulo_teste_visao(payload):
    print(f"👁️ Sensor de visão reagiu à mudança: {payload['novo_modo']}")

async def main():
    print("Iniciando N.I.N.A - Booting...")
    
    # Inicia o barramento
    await barramento_central.iniciar()
    
    # Inscreve um módulo de teste
    barramento_central.inscrever("MUDANCA_ESTADO", modulo_teste_visao)
    
    # Testa a publicação de um evento
    await estado_central.alterar_modo(ModoVisao.GAME_AGUIA)
    
    # Mantém o sistema rodando por um segundo para dar tempo de processar
    await asyncio.sleep(1)
    
    # Encerra
    barramento_central.parar()
    print("N.I.N.A - Offline.")

if __name__ == "__main__":
    asyncio.run(main())uv add python-dotenv pydantic
