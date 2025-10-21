# 🎨 Complete Architecture - Visual Guide

## 🏗️ The Full Picture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        YOUR HOST MACHINE                                 │
│                                                                          │
│  You type: docker-compose up                                            │
│      ↓                                                                   │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                    DOCKER CONTAINER                              │   │
│  │                    (Isolated Environment)                        │   │
│  │                                                                   │   │
│  │  ┌──────────────────────────────────────────────────────────┐  │   │
│  │  │  🖥️  VIRTUAL DISPLAY :99 (1920x1080)                      │  │   │
│  │  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │  │   │
│  │  │  This is Claude's "computer"!                             │  │   │
│  │  │                                                             │  │   │
│  │  │  ┌────────────────────────────────────────────────────┐  │  │   │
│  │  │  │  🌐 Chromium Browser                                │  │  │   │
│  │  │  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │  │  │   │
│  │  │  │  Currently showing:                              │  │  │   │
│  │  │  │  https://newsletter.com/unsubscribe              │  │  │   │
│  │  │  │                                                   │  │  │   │
│  │  │  │  [ ] Unsubscribe from all        [Confirm]      │  │  │   │
│  │  │  │       ↑                               ↑          │  │  │   │
│  │  │  │    Claude clicks here          Claude clicks    │  │  │   │
│  │  │  └────────────────────────────────────────────────────┘  │  │   │
│  │  └─────────────────┬────────────────────────────────────────┘  │   │
│  │                    │                                            │   │
│  │                    │ pyautogui/PIL                             │   │
│  │                    │ (screenshot, click, type)                 │   │
│  │  ┌─────────────────▼────────────────────────────────────────┐  │   │
│  │  │  🤖 PYTHON AGENT PROCESS                                  │  │   │
│  │  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │  │   │
│  │  │  Your code running!                                        │  │   │
│  │  │                                                             │  │   │
│  │  │  LangGraph Workflow:                                       │  │   │
│  │  │  ├─ EmailReaderAgent ──┐                                  │  │   │
│  │  │  ├─ ClassifierAgent    │                                  │  │   │
│  │  │  ├─ SenderProfileAgent │                                  │  │   │
│  │  │  ├─ DecisionAgent      │                                  │  │   │
│  │  │  └─ UnsubscribeAgent ──┤                                  │  │   │
│  │  │                         │                                  │  │   │
│  │  │  Computer-Use Tool ─────┤                                  │  │   │
│  │  │  (controls display :99) │                                  │  │   │
│  │  │                         │                                  │  │   │
│  │  │  MCP Client ────────────┘                                  │  │   │
│  │  │  (subprocess communication)                                │  │   │
│  │  └──────────────┬──────────────────────────────────────────┘  │   │
│  │                 │ subprocess.Popen()                          │   │
│  │                 │ stdin/stdout pipes                          │   │
│  │  ┌──────────────▼──────────────────────────────────────────┐  │   │
│  │  │  📧 GMAIL MCP SERVER (Node.js)                           │  │   │
│  │  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │  │   │
│  │  │  Child process of Python agent                           │  │   │
│  │  │                                                            │  │   │
│  │  │  Reads: /app/gmail-mcp-server/token.json 🔐             │  │   │
│  │  │  Calls: Gmail API with OAuth                             │  │   │
│  │  │  Returns: Email data (JSON)                              │  │   │
│  │  │                                                            │  │   │
│  │  │  ❌ Python agent never reads token.json                  │  │   │
│  │  │  ✅ Only MCP process has OAuth access                    │  │   │
│  │  └────────────────────────────────────────────────────────┘  │   │
│  │                                                                 │   │
│  │  ┌──────────────────────────────────────────────────────────┐  │   │
│  │  │  👁️  x11vnc (VNC Server)                                  │  │   │
│  │  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │  │   │
│  │  │  Streams display :99 to port 5900                        │  │   │
│  │  └────────────────┬─────────────────────────────────────────┘  │   │
│  │                   │                                             │   │
│  │                   │ Port 5900                                   │   │
│  └───────────────────┼─────────────────────────────────────────────┘   │
│                      │                                                  │
│                      │ VNC Protocol                                     │
│  ┌───────────────────▼────────────────────────────────────────────┐   │
│  │  🖥️  Your VNC Client (RealVNC, TightVNC, etc.)                 │   │
│  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈  │   │
│  │  Connect to: localhost:5900                                    │   │
│  │  Watch: Agent controlling browser in real-time!                │   │
│  └────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Data Flow: Complete Picture

### **Fetching Emails**

```
User: python src/main.py run
  ↓
Docker Container:
  ↓
Python Agent (PID 123):
  ├─ Workflow.run()
  └─ EmailReaderAgent.fetch_emails()
      ↓
  MCP Client:
  ├─ Start MCP subprocess
  └─ send_request("gmail/messages/list")
      ↓ subprocess stdin
  Node MCP Server (PID 456):
  ├─ Reads request from stdin
  ├─ Reads token.json 🔐
  ├─ Calls Gmail API
  └─ Writes response to stdout
      ↓ subprocess stdout
  MCP Client:
  └─ Receives email data
      ↓
  EmailReaderAgent:
  └─ Returns EmailBatch
      ↓
Workflow continues...
```

### **Unsubscribing**

```
Decision: UNSUBSCRIBE
  ↓
UnsubscribeAgent.unsubscribe()
  ↓
Opens browser on DISPLAY=:99:
  webbrowser.open("https://...")
      ↓
  Chromium opens on virtual display
      ↓
  ┌─────────────────────────────────┐
  │  CLAUDE'S LOOP (up to 15 times) │
  ├─────────────────────────────────┤
  │  1. Screenshot DISPLAY=:99      │
  │     └─ PIL.ImageGrab.grab()     │
  │                                  │
  │  2. Send to Claude               │
  │     └─ "Here's the page..."     │
  │                                  │
  │  3. Claude analyzes             │
  │     └─ "I see button at (x,y)" │
  │                                  │
  │  4. Claude returns action       │
  │     └─ left_click(850, 450)    │
  │                                  │
  │  5. Execute on DISPLAY=:99      │
  │     └─ pyautogui.click(850,450)│
  │                                  │
  │  6. Send result back            │
  │     └─ "Clicked at (850, 450)" │
  │                                  │
  │  Loop continues...              │
  └─────────────────────────────────┘
      ↓
  Claude: "I see 'Successfully unsubscribed'"
      ↓
  Agent: status = SUCCESS ✅
```

---

## 🎯 Key Points

### **1. Virtual Computer**

✅ **YES** - Xvfb provides virtual display  
✅ **YES** - Chromium runs on it  
✅ **YES** - Claude controls it  
✅ **YES** - You can watch it (VNC)  

### **2. MCP Connection**

✅ **Same container** - MCP runs as subprocess  
✅ **stdio communication** - Parent/child process  
✅ **Credentials isolated** - Different process  
✅ **Simple deployment** - No networking needed  

### **3. Security**

✅ **Container isolated** from host  
✅ **Virtual display** (not your screen)  
✅ **MCP separate process** (credential isolation)  
✅ **Minimal privileges** (Docker hardening)  

---

## 🔍 Verify the Setup

### **Check Virtual Display**

```bash
docker-compose exec unsubscriber-agent bash

# Inside container:
echo $DISPLAY
# Should show: :99

ps aux | grep Xvfb
# Should show: Xvfb :99 -screen 0 1920x1080x24

DISPLAY=:99 chromium --version
# Should show: Chromium version...
```

### **Check MCP Server**

```bash
# Inside container:
ls /app/gmail-mcp-server/
# Should show: index.js, token.json, etc.

node /app/gmail-mcp-server/index.js --help
# Should work (if MCP supports it)
```

### **Watch It Work**

```bash
# Terminal 1:
docker-compose up

# Terminal 2 (watch logs):
docker-compose logs -f

# VNC Client:
# Connect to localhost:5900
# See the virtual desktop!
```

---

## 📊 Summary Table

| Component | Location | Purpose | Access |
|-----------|----------|---------|--------|
| **Xvfb :99** | Container | Virtual display | Claude controls |
| **Chromium** | Container (on :99) | Browser | Opens unsubscribe pages |
| **Python Agent** | Container | Your code | Controls display & MCP |
| **MCP Server** | Container (subprocess) | Gmail access | Has OAuth tokens |
| **x11vnc** | Container | VNC server | You watch via :5900 |
| **token.json** | Container filesystem | OAuth credentials | Only MCP reads |

---

## ✨ Final Answer

### **"How does the agent have access to the browser and remote MCP?"**

**Browser Access:**
- ✅ Xvfb virtual display (:99) in container
- ✅ Chromium opens on that display
- ✅ Agent controls via pyautogui/PIL
- ✅ Per Anthropic docs ✅

**MCP Access:**
- ✅ MCP in SAME container (not remote)
- ✅ Spawned as subprocess
- ✅ stdio communication
- ✅ Simple and secure ✅

**Security:**
- ✅ Container isolated from host
- ✅ Virtual display (not your screen)
- ✅ OAuth in MCP process only
- ✅ All per Anthropic guidelines ✅

**You can:**
- ✅ Watch via VNC (localhost:5900)
- ✅ See browser navigation
- ✅ Monitor agent work
- ✅ All in real-time!

---

Everything is properly architected following best practices! 🎉

Run `docker-compose up` and connect VNC viewer to see it in action! 🚀

