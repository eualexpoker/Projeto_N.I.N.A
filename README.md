# N.I.N.A. - Núcleo de Inteligência Neural Avançada

## 1. Visão Geral
O projeto **N.I.N.A.** é um sistema avançado de navegação autônoma e interação inteligente, construído com uma arquitetura limpa e estritamente tipada. O sistema é fundamentado em uma comunicação baseada em eventos (Pub/Sub) assíncronos, permitindo que diferentes módulos (sentidos, cognição e atuadores) interajam de forma desacoplada e eficiente através de um barramento central de prioridades.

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
│   ├── prompts/
│   └── settings.py
├── interfaces/
│   └── telegram_api.py
├── nucleo/
│   ├── barramento.py
│   ├── gerenciador_estado.py
│   ├── monitor_processos.py
│   └── orquestrador.py
├── sentidos/
│   ├── audicao_voz.py
│   ├── captura_tela.py
│   ├── visao_reflexos.py
│   └── visao_semantica.py
├── .env.example
├── .gitignore
├── main.py
├── pyproject.toml
└── uv.lock
```

## 3. Dicionário de Arquivos

### Pastas Principais
- **`atuadores/`**: Módulos que executam ações no mundo real ou digital (hardware, software e controle motor).
- **`cognicao/`**: O cérebro do sistema, integrando LLMs (Gemini), lógica de decisão e memória vetorial (Qdrant).
- **`config/`**: Centraliza configurações globais, definições de sistema e prompts para os modelos de IA.
- **`interfaces/`**: Camada de comunicação externa, como a integração com a API do Telegram.
- **`nucleo/`**: Contém a lógica fundamental de funcionamento, orquestração e barramento de eventos.
- **`sentidos/`**: Responsável pela percepção do ambiente, incluindo captura de tela, visão computacional e processamento de áudio.

### Arquivos Chave do Núcleo
- **`nucleo/barramento.py`**: Implementa o `BarramentoEventos`, um sistema Pub/Sub assíncrono que utiliza uma fila de prioridades (`asyncio.PriorityQueue`). Ele permite que eventos sejam publicados com níveis de prioridade (`CRITICAL`, `COMMAND`, `CHATTER`) e despachados para assinantes de forma eficiente.
- **`nucleo/gerenciador_estado.py`**: Contém o `GerenciadorEstado`, responsável por controlar o modo de operação atual do sistema (ex: `NORMAL`, `GAME_AGUIA`). Qualquer mudança de estado é automaticamente publicada no barramento central.
- **`main.py`**: Arquivo de inicialização que realiza o boot do sistema, registra módulos de teste e valida a integridade do barramento de eventos.

## 4. Setup Atual

### Pré-requisitos
- Python 3.10 ou superior.
- Gerenciador de pacotes `uv` (recomendado).

### Instalação e Configuração
1. **Ambiente Virtual**:
   Crie e ative o ambiente virtual utilizando o `uv`:
   ```bash
   uv venv
   # No Windows:
   .venv\Scripts\activate
   # No Linux/macOS:
   source .venv/bin/activate
   ```

2. **Dependências**:
   Instale as dependências do projeto:
   ```bash
   uv sync
   ```

3. **Variáveis de Ambiente**:
   Crie um arquivo `.env` na raiz do projeto baseado no exemplo:
   ```bash
   cp .env.example .env
   ```
   Edite o arquivo `.env` e insira sua `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN`.

### Execução
Para testar o funcionamento do núcleo e o sistema de eventos, execute o boot rápido:
```bash
python main.py
```
O sistema deverá iniciar, simular uma mudança de estado e encerrar confirmando o processamento do evento.
