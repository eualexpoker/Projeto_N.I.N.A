# N.I.N.A. — Documentação do Projeto (Estado Atual)
## 1. Visão Geral
O **N.I.N.A. (Neuro-Interativa de Navegação Autônoma)** é um sistema modular em Python (>= 3.10) com arquitetura orientada a eventos (Pub/Sub) para integrar **Sentidos** (áudio e visão), **Cognição** (Gemini Live via `google-genai`) e **Atuadores** (ações). O núcleo do sistema é um barramento assíncrono com prioridades, além de um gerenciador global de estado (ex.: modos de visão) e telemetria de custos/tokens (FinOps).

Dependências principais (ver [pyproject.toml](file:///e:/Projeto%20Nina/pyproject.toml)): `google-genai`, `pyaudio`, `pynput`, `mss`, `pillow`, `pydantic`, `python-dotenv`, `uv` (gerenciamento de ambiente).

## 2. Árvore de Diretórios
```text
.
├── atuadores/
│   ├── acao_hardware.py
│   ├── acao_software.py
│   └── controlador_maos.py
├── cognicao/
│   ├── gemini_live.py
│   ├── logica_decisao.py
│   └── qdrant_cliente.py
├── config/
│   ├── README.md
│   └── settings.py
├── interfaces/
│   └── telegram_api.py
├── nucleo/
│   ├── barramento.py
│   ├── finops.py
│   ├── gerenciador_estado.py
│   ├── modelos.py
│   ├── monitor_processos.py
│   └── orquestrador.py
├── sentidos/
│   ├── audicao_voz.py
│   ├── captura_tela.py
│   ├── visao_reflexos.py
│   └── visao_semantica.py
├── .gitignore
├── README.md
├── main.py
├── pyproject.toml
└── uv.lock
```

## 3. Dicionário de Arquivos
### Raiz
- **`.gitignore`**: Regras de ignore para arquivos gerados e ambiente local.
- **`README.md`**: Documentação geral do projeto (visão, árvore, dicionário e setup).
- **`main.py`**: Ponto de entrada; inicializa o barramento, o FinOps, a audição, a visão e inicia a cognição (Gemini Live) em background.
- **`pyproject.toml`**: Metadados do projeto e dependências.
- **`uv.lock`**: Lockfile do `uv` para reproduzir versões das dependências.

### `nucleo/` (Fundação)
- **`nucleo/barramento.py`**: Barramento Pub/Sub assíncrono com `asyncio.PriorityQueue` e despacho por tópicos.
  - `PrioridadeEvento` define prioridades (inclui `SHUTDOWN=-1` para encerramento ordenável).
  - `Evento` é ordenável por prioridade (campos `topico`/`payload` não participam da comparação).
  - `_processar_eventos()` consome a fila e despacha callbacks: corrotinas via `asyncio.create_task`, funções síncronas via `call_soon`.
  - `parar()` injeta um `Evento` de `SHUTDOWN` para acordar a fila e encerrar o loop sem risco de `TypeError`.
- **`nucleo/gerenciador_estado.py`**: Estado global do sistema (ex.: `ModoVisao`) com sincronização thread-safe.
  - `lock_estado` protege leitura/escrita de `modo_atual`.
  - `obter_modo_atual()` permite leitura cross-thread sem corrida (ex.: callbacks do `pynput`).
  - `alterar_modo()` atualiza o estado e publica `MUDANCA_ESTADO` no barramento (prioridade `COMMAND`).
- **`nucleo/finops.py`**: Telemetria determinística de tokens/custos (entrada/saída de áudio, imagens e texto), com cotação USD/BRL e relatório por turno + extrato final.
- **`nucleo/modelos.py`**: Contratos de dados tipados (Pydantic), incluindo `ModoVisao` e `EventoVisao`.
- **`nucleo/monitor_processos.py`**: Placeholder para monitoramento/observabilidade do processo.
- **`nucleo/orquestrador.py`**: Placeholder para coordenação de módulos e fluxo macro.

### `sentidos/` (Percepção)
- **`sentidos/audicao_voz.py`**: Captura de microfone com PTT (mouse/teclado via `pynput`) e playback de áudio; envia áudio cru por um duto `asyncio.Queue` (`fila_audio_mic`) para a Cognição.
- **`sentidos/captura_tela.py`**: Captura de tela com MSS + Pillow; faz offload de captura/encode via `barramento.executar_em_thread` e publica frames no tópico `FRAME_CAPTURADO` (também suporta captura sob demanda).
- **`sentidos/visao_reflexos.py`**: Placeholder para visão reativa/rápida.
- **`sentidos/visao_semantica.py`**: Placeholder para visão semântica.

### `cognicao/` (Cérebro)
- **`cognicao/gemini_live.py`**: Integração com Gemini Live (`google-genai` v1beta), streaming de áudio bidirecional e envio de frames do barramento; inclui trava de rede (`asyncio.Lock`) e FinOps por envio.
- **`cognicao/logica_decisao.py`**: Placeholder para lógica de decisão.
- **`cognicao/qdrant_cliente.py`**: Placeholder para cliente Qdrant (memória vetorial).

### `atuadores/` (Ação)
- **`atuadores/acao_hardware.py`**: Placeholder para ações em hardware/periféricos.
- **`atuadores/acao_software.py`**: Placeholder para ações no sistema/OS.
- **`atuadores/controlador_maos.py`**: Placeholder para controle de inputs (“mãos”).

### `interfaces/` (Integrações externas)
- **`interfaces/telegram_api.py`**: Placeholder para integração com Telegram.

### `config/` (Configuração)
- **`config/settings.py`**: Placeholder para centralização de configurações do projeto.
- **`config/README.md`**: Este documento (estado atual, árvore, dicionário e setup).

## 4. Setup Atual
### 1) Pré-requisitos
1. Python 3.10+.
2. `uv` instalado (recomendado para venv e dependências).
3. Dependências de sistema do `pyaudio`/PortAudio conforme o SO.

### 2) Ambiente virtual e dependências (uv)
1. Criar o venv:
```bash
uv venv
```
2. Ativar o venv:
```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```
3. Instalar/sincronizar dependências:
```bash
uv sync
```

### 3) Variáveis de ambiente
1. Criar um arquivo `.env` na raiz (mesma pasta do `main.py`).
2. Definir no mínimo:
```env
GEMINI_API_KEY=sua_chave_aqui
```

### 4) Execução
1. Rodar o sistema:
```bash
python main.py
```

Notas:
- No Windows, `main.py` ajusta a política do event loop para compatibilidade.
- Controles principais: F9/F10/F11 alternam modos de visão; botão do meio do mouse ativa o PTT; `CTRL+C` encerra e imprime o extrato final do FinOps.
