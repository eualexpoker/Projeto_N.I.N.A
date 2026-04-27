# N.I.N.A. - Neuro-Interativa de Navegação Autônoma

## 1. Visão Geral
O projeto **N.I.N.A.** é um sistema modular em Python (>= 3.10) para percepção (sentidos), cognição (LLM via Gemini Live) e atuação, orquestrado por um barramento Pub/Sub assíncrono com prioridades. Na Fase 1.1, o foco está em áudio bidirecional com Push-to-Talk (PTT), integração com a Live API (`google-genai`) e telemetria financeira determinística (FinOps) baseada em tokens de áudio.

Dependências principais (ver [pyproject.toml](file:///e:/Projeto%20Nina/pyproject.toml)): `google-genai`, `pyaudio`, `pynput`, `pydantic`, `python-dotenv`.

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
- **`README.md`**: Documentação do estado atual do projeto.
- **`main.py`**: Ponto de entrada; inicializa barramento, FinOps, audição e inicia a conexão do Gemini em background.
- **`pyproject.toml`**: Metadados do projeto e dependências (usado por `uv`).
- **`uv.lock`**: Lockfile do `uv` para reproduzir versões das dependências.

### `nucleo/` (Fundação)
- **`nucleo/barramento.py`**: Implementa o **BarramentoEventos** (Pub/Sub) com `asyncio.PriorityQueue`.
  - Define `PrioridadeEvento` (CRITICAL/COMMAND/CHATTER) e um `Evento` ordenável por prioridade.
  - Mantém um dicionário de inscritos por tópico e despacha callbacks sem bloquear: corrotinas via `asyncio.create_task`, funções síncronas via `call_soon`.
  - Inclui `ThreadPoolExecutor` global e o helper `executar_em_thread()` para offload de tarefas bloqueantes.
- **`nucleo/gerenciador_estado.py`**: Centraliza o estado global (ex.: `ModoVisao`) e publica mudanças no barramento.
  - `alterar_modo()` atualiza `modo_atual` e emite `MUDANCA_ESTADO` com prioridade `COMMAND`.
- **`nucleo/finops.py`**: Telemetria de tokens/custos (FinOps), com cotação USD/BRL em tempo real e relatórios por turno + extrato final.
- **`nucleo/modelos.py`**: Modelos tipados (Pydantic) para payloads/eventos do barramento (contratos de dados).
- **`nucleo/monitor_processos.py`**: Utilitários para monitoramento/observabilidade de processos do sistema (base para saúde/telemetria).
- **`nucleo/orquestrador.py`**: Coordenação de módulos e fluxo macro do sistema (ponto de composição/integração).

### `sentidos/` (Percepção)
- **`sentidos/audicao_voz.py`**: Captura de microfone e controle PTT via `pynput`; envia áudio por um duto `asyncio.Queue` (`fila_audio_mic`) para consumo sequencial pela cognição.
- **`sentidos/captura_tela.py`**: Captura de tela para módulos de visão.
- **`sentidos/visao_reflexos.py`**: Processamento reativo/rápido (reflexos) baseado em visão.
- **`sentidos/visao_semantica.py`**: Interpretação semântica do cenário (camada mais “inteligente” de visão).

### `cognicao/` (Cérebro)
- **`cognicao/gemini_live.py`**: Integração com **Gemini Live** (`google-genai` v1beta), áudio bidirecional e fluxo de entrada linear (sentinela `FIM_PTT`) para manter ordem FIFO.
- **`cognicao/logica_decisao.py`**: Camada de decisão que transforma sinais (sentidos/estado) em intenções/ações.
- **`cognicao/qdrant_cliente.py`**: Cliente de memória vetorial (Qdrant) para busca/armazenamento semântico.

### `atuadores/` (Ação)
- **`atuadores/acao_hardware.py`**: Ações que interagem com hardware/periféricos.
- **`atuadores/acao_software.py`**: Ações no ambiente de software (automação/atalhos).
- **`atuadores/controlador_maos.py`**: Controle motor/inputs (ponte entre decisão e execução).

### `interfaces/` (Integrações externas)
- **`interfaces/telegram_api.py`**: Integração com Telegram (canal externo de comandos/telemetria).

### `config/` (Configuração)
- **`config/settings.py`**: Centralização de configurações globais (valores padrão, paths, toggles).

## 4. Setup Atual

### 1) Pré-requisitos
1. Python 3.10+.
2. `uv` instalado (recomendado para gerenciar venv e deps).
3. Dependências de sistema para `pyaudio` (ex.: PortAudio), conforme seu SO.

### 2) Ambiente virtual e dependências
1. Crie o venv:
```bash
uv venv
```
2. Ative o venv:
```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```
3. Instale/ sincronize dependências:
```bash
uv sync
```

### 3) Variáveis de ambiente
1. Crie um arquivo `.env` na raiz (mesma pasta do `main.py`).
2. Defina no mínimo:
```env
GEMINI_API_KEY=coloque_sua_chave_aqui
```

### 4) Execução
Rode o sistema:
```bash
python main.py
```

Observações:
- No Windows, o `main.py` ajusta a política do event loop para compatibilidade.
- O PTT é acionado pelo **botão do meio do mouse** (conforme os logs do `main.py`). Ao finalizar, o sistema imprime relatórios de FinOps por turno e um extrato final ao encerrar (CTRL+C).
