# Quick Start Guide

Get the Multi-Agent Email Unsubscriber running in 5 minutes!

## Prerequisites

- Python 3.10 or higher
- Node.js (for Gmail MCP server)
- OpenRouter API key OR Anthropic API key
- Gmail account

## Step 1: Clone and Setup

```bash
# Clone the repository (if not already done)
cd unsubscriber-agent

# Run the setup script
bash scripts/setup.sh

# Activate the virtual environment
source venv/bin/activate
```

The setup script will:
- Create a Python virtual environment
- Install all dependencies
- Create `.env` from the example file

## Step 2: Configure API Keys

Edit `.env` and add your API keys:

```bash
# For OpenRouter (recommended for testing)
OPENROUTER_API_KEY=your_key_here

# OR for direct Anthropic
ANTHROPIC_API_KEY=your_key_here
```

**Getting API Keys:**
- OpenRouter: https://openrouter.ai/keys
- Anthropic: https://console.anthropic.com/settings/keys

## Step 3: Gmail MCP Server Setup

### Option A: Local Setup (Recommended)

1. Clone the Gmail MCP server:
```bash
cd ..
git clone https://github.com/GongRzhe/Gmail-MCP-Server
cd Gmail-MCP-Server
npm install
```

2. Configure OAuth (follow Gmail-MCP-Server README)

3. Update `.env` in unsubscriber-agent:
```bash
MCP_SERVER_COMMAND=node
MCP_SERVER_ARGS=/path/to/Gmail-MCP-Server/index.js
```

### Option B: Test Without Gmail (Mock Mode)

For testing the system without Gmail integration, you can use mock data. Tests use mocked MCP responses automatically.

## Step 4: First Run (Dry Run)

Run in dry-run mode to test without making actual changes:

```bash
python src/main.py run --max-emails 5 --dry-run
```

Expected output:
```
✅ Workflow completed successfully!
📧 Emails processed: 5
📊 Decisions made: [...]
🔄 Unsubscribe results: [...]
```

## Step 5: Run Tests

Verify everything works:

```bash
# Test Phase 1 (Foundation)
pytest tests/phase1/ -v

# Test all phases
pytest -v
```

## Step 6: Real Run

Once you're confident, run without dry-run:

```bash
python src/main.py run --max-emails 10
```

## Common Commands

```bash
# Run with custom limits
python src/main.py run --max-emails 20 --dry-run

# Save results to file
python src/main.py run --max-emails 10 --output results.json

# Check system status
python src/main.py status

# Review decisions (coming soon)
python src/main.py review
```

## Model Configuration

### Using OpenRouter (Easiest)

Edit `.env`:
```bash
EMAIL_READER_MODEL=openrouter/anthropic/claude-3.5-sonnet
CLASSIFIER_MODEL=openrouter/meta-llama/llama-3.1-8b-instruct
DECISION_MODEL=openrouter/anthropic/claude-3.5-sonnet
```

### Using Local Ollama

1. Install Ollama: https://ollama.com
2. Pull a model: `ollama pull llama3`
3. Edit `.env`:
```bash
EMAIL_READER_MODEL=ollama/llama3
CLASSIFIER_MODEL=ollama/llama3
DECISION_MODEL=ollama/llama3
```

### Mix and Match

```bash
# Use OpenRouter for complex reasoning, Ollama for classification
DECISION_MODEL=openrouter/anthropic/claude-3.5-sonnet
CLASSIFIER_MODEL=ollama/llama3
```

## Troubleshooting

### "No module named pytest"
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### "OPENROUTER_API_KEY not set"
Edit `.env` and add your API key, then restart.

### "Gmail MCP connection failed"
1. Verify Gmail MCP server is running
2. Check MCP_SERVER_ARGS path in `.env`
3. Ensure OAuth is configured correctly

### "ChromaDB error"
```bash
# Clear the database and restart
rm -rf ./data/chroma
```

## Next Steps

1. **Read ARCHITECTURE.md** to understand the system design
2. **Customize prompts** in `src/prompts/` for your needs
3. **Adjust thresholds** in decision logic
4. **Provide feedback** to improve decision accuracy
5. **Explore logs** in structured JSON format

## Tips

- Start with `--dry-run` to test safely
- Use `--max-emails 5` for quick testing
- Check `src/main.py status` to verify configuration
- Review logs for debugging (structured JSON)
- Test with known newsletters first

## Getting Help

- Check ARCHITECTURE.md for detailed documentation
- Review test files for usage examples
- Check logs for error details
- Open an issue on GitHub

## Safety Notes

⚠️ **Important:**
- Always test with `--dry-run` first
- Review decisions before executing
- The system will ask for confirmation on uncertain cases
- CAPTCHAs will pause and require human intervention
- All actions are logged for audit

Happy unsubscribing! 🎉

