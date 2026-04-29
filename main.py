import asyncio
import sys
from nucleo.barramento import barramento_central
from nucleo.finops import monitor_finops
from sentidos.audicao_voz import audicao_central
from sentidos.captura_tela import MotorVisaoTela
from cognicao.gemini_live import gemini_central

async def main():
    print("--- N.I.N.A. | Fase 1.1: Sistema de Áudio e Cognição Live ---")
    
    # 1. Inicializa Barramento Central
    await barramento_central.iniciar()

    motor_visao = MotorVisaoTela(barramento_central)
    motor_visao.iniciar()
    
    # 1.1 Inicializa Monitor de FinOps (Telemetria de Custos)
    await monitor_finops.iniciar()
    
    # 2. Inicializa Módulo de Audição e Periféricos
    await audicao_central.iniciar()
    
    # 3. Inicializa Módulo Cognitivo (Gemini Live)
    # Roda em background pois contém um loop de conexão persistente
    asyncio.create_task(gemini_central.conectar())
    
    print("\n[STATUS] Sistema Online e Operacional.")
    print("[INFO] Comandos Disponíveis:")
    print("  - F9, F10, F11: Alternar Modos de Visão")
    print("  - Botão Meio Mouse: Push-to-Talk (Falar com N.I.N.A)")
    print("  - CTRL+C: Encerrar Sistema\n")

    try:
        # Mantém o processo principal ativo
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n[SISTEMA] Sinal de encerramento recebido.")
    finally:
        print("[SISTEMA] Finalizando módulos...")
        audicao_central.parar()
        motor_visao.parar()
        gemini_central.parar()
        barramento_central.parar()
        
        # 4. Relatório Final de Custos (FinOps)
        monitor_finops.imprimir_extrato_final()
        
        print("[SISTEMA] N.I.N.A Offline.")

if __name__ == "__main__":
    # Garante suporte a caracteres especiais no terminal Windows
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
