#!/bin/bash
set -e

echo "🚀 Starting Multi-Agent Email Unsubscriber in Docker..."

echo "📺 Starting virtual display (Xvfb)..."
Xvfb :99 -screen 0 1920x1080x24 &
XVFB_PID=$!

sleep 2

echo "🪟 Starting window manager (Fluxbox)..."
fluxbox &

echo "👁️  Starting VNC server (connect to localhost:5900)..."
x11vnc -display :99 -forever -shared -nopw &

echo "✅ Display setup complete!"
echo "   - Virtual display: :99 (1920x1080)"
echo "   - VNC access: localhost:5900"
echo ""

if [ "$1" == "bash" ]; then
    echo "🐚 Starting interactive bash..."
    exec bash
else
    echo "🤖 Starting agent workflow..."
    echo ""
    
    if [ -z "$GMAIL_MCP_PATH" ]; then
        echo "⚠️  GMAIL_MCP_PATH not set. Gmail MCP server must be configured."
        echo "   Set GMAIL_MCP_PATH in docker-compose.yml or mount Gmail MCP server."
    fi
    
    exec python src/main.py "$@"
fi

