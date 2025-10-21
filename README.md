# 🤖 Multi-Agent Email Unsubscriber System

A sophisticated Python-based multi-agent system that intelligently manages email unsubscriptions using LangGraph orchestration, LiteLLM for model flexibility, and Anthropic's computer-use capability for automation.

**✨ Highlights:**
- 🎯 **Smart Decision Making** - Learns your preferences over time using vector memory
- 🔄 **Automated Unsubscribe** - Uses computer-use models to navigate unsubscribe flows
- 🧠 **Six Specialized Agents** - Email reader, classifier, sender profiler, decision engine, unsubscribe executor, conversational interface
- 🔌 **Model Flexibility** - Swap between OpenRouter, Anthropic, Ollama, or any OpenAI-compatible API
- 📊 **Pattern Recognition** - ChromaDB vector store for similarity-based learning
- 🛡️ **Safety First** - Human-in-the-loop for critical decisions, dry-run mode, CAPTCHA detection

## Architecture

This system implements six modular agents orchestrated through LangGraph:

1. **Email Reader Agent** - Retrieves and parses emails from Gmail via MCP
2. **Classifier Agent** - Categorizes emails (newsletter, promotional, transactional, etc.)
3. **Sender Profile Agent** - Analyzes sender behavior and patterns
4. **Decision Agent** - Learns preferences and decides whether to unsubscribe
5. **Unsubscribe Agent** - Automates unsubscribe flows using computer-use models
6. **Conversational Agent** - Provides user interface and collects feedback

### Design Patterns

- **Factory Pattern**: Model and tool instantiation
- **Adapter Pattern**: MCP client, LiteLLM provider wrappers
- **Strategy Pattern**: Agent implementations with ReAct loops
- **Command Pattern**: Agent actions and tool executions
- **Repository Pattern**: Vector memory and sender profiles
- **Mediator Pattern**: Agent coordination in workflow
- **Observer Pattern**: State transition monitoring
- **Decorator Pattern**: Logging, error handling, performance tracking

## Installation

### Prerequisites

- Python 3.10+
- Node.js (for Gmail MCP server)
- OpenRouter API key or Anthropic API key

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd unsubscriber-agent
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp env.example .env
# Edit .env with your API keys and configuration
```

5. Set up Gmail MCP server (see Gmail MCP Setup below)

## Configuration

### Model Configuration

The system uses LiteLLM for maximum model flexibility. Each agent can use a different model:

```bash
# Use OpenRouter
EMAIL_READER_MODEL=openrouter/anthropic/claude-3.5-sonnet
CLASSIFIER_MODEL=openrouter/meta-llama/llama-3.1-8b-instruct

# Switch to local Ollama
EMAIL_READER_MODEL=ollama/llama3
CLASSIFIER_MODEL=ollama/llama3

# Mix providers
DECISION_MODEL=openrouter/anthropic/claude-3.5-sonnet
UNSUBSCRIBE_MODEL=anthropic/claude-3.5-sonnet  # Direct Anthropic
```

### Model Aliases

Use convenient aliases instead of full model names:

- `fast` → `openrouter/meta-llama/llama-3.1-8b-instruct`
- `smart` → `openrouter/anthropic/claude-3.5-sonnet`
- `reasoning` → `openrouter/anthropic/claude-3.5-sonnet`
- `local` → `ollama/llama3`

## Gmail MCP Setup

### **🔐 IMPORTANT: Which Email Will the Agent Access?**

The agent will access **whichever Gmail account you authenticate during setup**. Choose carefully!

### **Step 1: Get Google Cloud OAuth Credentials**

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create project → Enable **Gmail API**
3. Create **OAuth 2.0 Client ID** (type: Desktop app)
4. Download JSON → Rename to `gcp-oauth.keys.json`
Note: To change email: Delete ~/.gmail-mcp/token.json and run node setup.js again with different Gmail account.

### **Step 2: Clone Gmail MCP Server**

```bash
cd ..
git clone https://github.com/GongRzhe/Gmail-MCP-Server
cd Gmail-MCP-Server
npm install
```

### **Step 3: Authenticate YOUR Gmail** 

```bash
# Place OAuth credentials
mkdir -p ~/.gmail-mcp
cp /path/to/gcp-oauth.keys.json ~/.gmail-mcp/

# Run authentication (opens browser)
node setup.js
```

**⚠️ CRITICAL:** When browser opens:
- **Log in with the Gmail account** you want the agent to access
- This determines which email the agent reads from!
- Recommend: Use a **test account** first
- Click **"Allow"** to grant permissions
- Tokens saved to `~/.gmail-mcp/token.json`

### **Step 4: Verify Authentication**

```bash
# Check tokens exist
ls ~/.gmail-mcp/token.json
# Should exist ✅

# Test MCP server
node index.js
# Should start successfully
```

### **Step 5: Configure Unsubscriber Agent**

```bash
cd ../unsubscriber-agent

# Update .env:
MCP_SERVER_COMMAND=node
MCP_SERVER_ARGS=/absolute/path/to/Gmail-MCP-Server/index.js

# For Docker:
export GMAIL_MCP_PATH=/absolute/path/to/Gmail-MCP-Server
```

## Usage

### Run the System

```bash
python src/main.py run
```

### Dry Run (No actual unsubscribes)

```bash
python src/main.py run --dry-run
```

### Review and Provide Feedback

```bash
python src/main.py review
```

### Check Status

```bash
python src/main.py status
```

## Testing

### Run All Tests

```bash
pytest
```

### Run Phase-Specific Tests

```bash
pytest tests/phase1/  # Foundation tests
pytest tests/phase2/  # Gmail MCP integration tests
pytest tests/phase3/  # Classification tests
pytest tests/phase4/  # Decision engine tests
pytest tests/phase5/  # Unsubscribe automation tests
pytest tests/phase6/  # Orchestration tests
```

### Run with Coverage

```bash
pytest --cov=src --cov-report=html
```

## Development

### Type Checking

```bash
mypy src/
```

### Project Structure

```
unsubscriber-agent/
├── src/
│   ├── agents/           # Agent implementations
│   ├── tools/            # Tool abstractions
│   ├── models/           # LLM provider wrappers
│   ├── memory/           # Vector DB and repositories
│   ├── orchestration/    # LangGraph workflow
│   ├── schemas/          # Pydantic models
│   ├── prompts/          # Prompt templates
│   ├── utils/            # Logging, config, helpers
│   └── main.py           # CLI entry point
├── tests/                # Phase-organized tests
├── data/                 # ChromaDB and local storage
└── requirements.txt
```

## Features

- ✅ Multi-model support via LiteLLM (OpenRouter, Anthropic, Ollama, etc.)
- ✅ Persistent memory with vector database (ChromaDB)
- ✅ Learning preferences from user feedback
- ✅ Computer-use automation for complex unsubscribe flows
- ✅ Human-in-the-loop for critical decisions
- ✅ Cost tracking per model/provider
- ✅ Comprehensive logging and observability
- ✅ Retry logic with exponential backoff
- ✅ Workflow persistence and resumption

## License

MIT

## Contributing

Contributions welcome! Please see ARCHITECTURE.md for detailed system design documentation.

