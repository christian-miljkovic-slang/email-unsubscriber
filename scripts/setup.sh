#!/bin/bash

echo "Setting up Multi-Agent Email Unsubscriber System..."

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f ".env" ]; then
    echo "Creating .env file from example..."
    cp env.example .env
    echo "⚠️  Please edit .env and add your API keys!"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys"
echo "2. Run tests: pytest tests/phase1/ -v"
echo "3. Set up Gmail MCP server (see README.md)"
echo ""
echo "To activate the environment:"
echo "  source venv/bin/activate"

