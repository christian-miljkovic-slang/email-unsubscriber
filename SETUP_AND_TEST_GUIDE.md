# 🚀 Complete Setup & End-to-End Testing Guide

This guide walks you through setting up Gmail MCP and testing the entire agent system.

---

## 📋 **Prerequisites Check**

Before starting, verify you have:

```bash
# Check Python
python3 --version  # Should be 3.11+

# Check Node.js
node --version     # Should be 18+
npm --version      # Should be 9+

# Check project structure
cd /Users/christian2/fun/unsubscriber-agent
ls venv/           # Virtual environment should exist
```

✅ If all above work, continue!

---

## Part 1: Gmail MCP Server Setup (15 minutes)

### **Step 1: Get Google OAuth Credentials**

1. **Go to Google Cloud Console:**
   - Visit: https://console.cloud.google.com
   - Sign in with your Google account

2. **Create a New Project:**
   ```
   - Click "Select a project" → "NEW PROJECT"
   - Name: "Email Unsubscriber Agent" (or your choice)
   - Click "CREATE"
   - Wait for creation, then select the project
   ```

3. **Enable Gmail API:**
   ```
   - In the left sidebar: "APIs & Services" → "Library"
   - Search: "Gmail API"
   - Click on "Gmail API"
   - Click "ENABLE"
   ```

4. **Create OAuth Consent Screen:**
   ```
   - Left sidebar: "APIs & Services" → "OAuth consent screen"
   - User Type: Select "External" → CREATE
   - App name: "Email Unsubscriber"
   - User support email: Your email
   - Developer contact: Your email
   - Click "SAVE AND CONTINUE"
   - Scopes: Click "SAVE AND CONTINUE" (skip for now)
   - Test users: Add your Gmail address → "SAVE AND CONTINUE"
   - Click "BACK TO DASHBOARD"
   ```

5. **Create OAuth 2.0 Credentials:**
   ```
   - Left sidebar: "APIs & Services" → "Credentials"
   - Click "+ CREATE CREDENTIALS" → "OAuth client ID"
   - Application type: "Desktop app"
   - Name: "Gmail MCP Client"
   - Click "CREATE"
   - Click "DOWNLOAD JSON" (downloads credentials)
   - Rename the downloaded file to: gcp-oauth.keys.json
   ```

### **Step 2: Clone and Setup Gmail MCP Server**

```bash
# Navigate to parent directory
cd /Users/christian2/fun/

# Clone the Gmail MCP Server
git clone https://github.com/GongRzhe/Gmail-MCP-Server.git
cd Gmail-MCP-Server

# Install dependencies
npm install

# Create config directory
mkdir -p ~/.gmail-mcp

# Copy your OAuth credentials
cp /path/to/your/downloaded/gcp-oauth.keys.json ~/.gmail-mcp/

# Verify file exists
ls ~/.gmail-mcp/gcp-oauth.keys.json
# Should show: /Users/christian2/.gmail-mcp/gcp-oauth.keys.json
```

### **Step 3: Authenticate Your Gmail Account**

```bash
# Still in Gmail-MCP-Server directory
node setup.js
```

**What will happen:**
1. Terminal shows: `Authorize this app by visiting this url: https://...`
2. Browser opens automatically (or copy/paste the URL)
3. **⚠️ CRITICAL CHOICE:** Log in with the Gmail account you want the agent to access
   - Use a **test/secondary account** for safety
   - This is the inbox the agent will read from!
4. Google warning: "Google hasn't verified this app" → Click "Advanced" → "Go to Email Unsubscriber (unsafe)"
5. Grant permissions: Check all boxes → Click "Allow"
6. Browser shows: "Authentication successful! You can close this tab."
7. Terminal shows: `✅ Authentication successful! Token saved.`

**Verify:**
```bash
# Check token file exists
ls ~/.gmail-mcp/token.json
# Should show: /Users/christian2/.gmail-mcp/token.json ✅

# Test the MCP server
node index.js
# Should see: "Gmail MCP Server running..." (press Ctrl+C to stop)
```

### **Step 4: Link MCP Server to Agent**

```bash
cd /Users/christian2/fun/unsubscriber-agent

# Update env.example with the MCP path
```

Edit `env.example` to update this line:
```bash
MCP_SERVER_ARGS=/Users/christian2/fun/Gmail-MCP-Server/index.js
```

---

## Part 2: Configure API Keys (5 minutes)

### **Step 1: Get API Keys**

You need at least ONE of these:

**Option A: OpenRouter (Recommended - access to many models)**
1. Go to: https://openrouter.ai/
2. Sign up / Log in
3. Go to: https://openrouter.ai/keys
4. Click "Create Key"
5. Copy the key: `sk-or-v1-...`

**Option B: Anthropic Direct (If you want direct Anthropic access)**
1. Go to: https://console.anthropic.com/
2. Sign up / Log in
3. Go to: https://console.anthropic.com/settings/keys
4. Click "Create Key"
5. Copy the key: `sk-ant-...`

**Option C: Both (Recommended for production)**
- OpenRouter for most agents
- Anthropic for computer-use agent

### **Step 2: Create .env File**

```bash
cd /Users/christian2/fun/unsubscriber-agent

# Copy example to .env
cp env.example .env

# Edit .env with your keys
nano .env  # or use your preferred editor
```

**Minimum required in .env:**
```bash
# At least one of these:
OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE

# MCP Server path (update to your actual path)
MCP_SERVER_ARGS=/Users/christian2/fun/Gmail-MCP-Server/index.js

# Optional but recommended
LANGFUSE_ENABLED=false  # Set to true if you want observability
```

Save and close (Ctrl+X, Y, Enter for nano)

---

## Part 3: End-to-End Testing (30 minutes)

### **Test 1: Verify Environment Setup**

```bash
cd /Users/christian2/fun/unsubscriber-agent
source venv/bin/activate

# Test that all imports work
python -c "from src.orchestration.workflow import EmailUnsubscriberWorkflow; print('✅ Imports successful')"

# Check system status
python src/main.py status
```

**Expected output:**
```
📊 System Status

Configuration:
  - Chroma DB Path: ./data/chroma
  - Log Level: INFO
  - Dry Run Mode: False

Model Configuration:
  - Email Reader: openrouter/anthropic/claude-3.5-sonnet
  - Classifier: openrouter/meta-llama/llama-3.1-8b-instruct
  - Decision: openrouter/anthropic/claude-3.5-sonnet
  - Unsubscribe: anthropic/claude-sonnet-4-5
```

### **Test 2: Test Gmail MCP Connection**

Create a test script:

```bash
cat > test_mcp.py << 'EOF'
#!/usr/bin/env python3
from src.tools.mcp_client import MCPClient
from src.schemas.email import EmailFilter

print("🔍 Testing Gmail MCP connection...")

try:
    # Initialize MCP client
    client = MCPClient()
    print("✅ MCP Client initialized")
    
    # Start server
    client.start_server()
    print("✅ MCP Server started")
    
    # Try to list emails
    email_filter = EmailFilter(
        max_results=5,
        unread_only=False,
        label_ids=["INBOX"]
    )
    
    batch = client.list_emails(email_filter)
    print(f"✅ Successfully fetched {len(batch.emails)} emails")
    
    # Show first email details
    if batch.emails:
        email = batch.emails[0]
        print(f"\n📧 Sample Email:")
        print(f"   From: {email.sender_email}")
        print(f"   Subject: {email.subject}")
        print(f"   Date: {email.date}")
    
    # Cleanup
    client.stop_server()
    print("\n✅ MCP test successful!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
EOF

chmod +x test_mcp.py
python test_mcp.py
```

**Expected output:**
```
🔍 Testing Gmail MCP connection...
✅ MCP Client initialized
✅ MCP Server started
✅ Successfully fetched 5 emails

📧 Sample Email:
   From: newsletter@example.com
   Subject: Weekly Newsletter
   Date: 2025-01-13 10:30:00

✅ MCP test successful!
```

### **Test 3: Test Individual Agents**

```bash
cat > test_agents.py << 'EOF'
#!/usr/bin/env python3
from src.agents.email_reader import EmailReaderAgent
from src.agents.classifier import ClassifierAgent
from src.schemas.email import Email, EmailAddress
from datetime import datetime

print("🧪 Testing individual agents...\n")

# Test 1: Email Reader Agent
print("1️⃣ Testing EmailReaderAgent...")
try:
    reader = EmailReaderAgent()
    batch = reader.fetch_emails(unread_only=False, max_results=3)
    print(f"   ✅ Fetched {len(batch.emails)} emails")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 2: Classifier Agent
print("\n2️⃣ Testing ClassifierAgent...")
try:
    classifier = ClassifierAgent()
    
    # Create a test email
    test_email = Email(
        id="test123",
        subject="Weekly Newsletter - Special Offer Inside!",
        from_address=EmailAddress(email="marketing@store.com", name="Store Marketing"),
        to_addresses=[EmailAddress(email="you@gmail.com")],
        date=datetime.now(),
        body_text="Get 50% off this week only! Subscribe to our newsletter."
    )
    
    # Classify it
    result = classifier.run({"email": test_email})
    if result["success"]:
        classification = result["result"]
        print(f"   ✅ Classification: {classification.category}")
        print(f"   ✅ Confidence: {classification.confidence:.2f}")
        print(f"   ✅ Is Marketing: {classification.is_marketing}")
    else:
        print(f"   ❌ Classification failed")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n✅ Agent tests complete!")
EOF

python test_agents.py
```

### **Test 4: Dry-Run End-to-End Test**

This is the **BIG TEST** - runs the entire workflow safely:

```bash
# Run with 5 emails max, dry-run mode (no actual unsubscribes)
python src/main.py run --max-emails 5 --dry-run

# With output file for inspection
python src/main.py run --max-emails 5 --dry-run --output test_results.json
```

**Expected output:**
```
INFO     {"event": "starting_workflow", "max_emails": 5, "dry_run": true}
INFO     {"event": "fetching_emails", "max_results": 5}
INFO     {"event": "emails_fetched", "count": 5}
INFO     {"event": "classifying_email", "email_id": "abc123..."}
INFO     {"event": "email_classified", "category": "newsletter"}
INFO     {"event": "profiling_sender", "sender": "news@example.com"}
INFO     {"event": "making_decision", "email_id": "abc123..."}
INFO     {"event": "decision_made", "decision": "unsubscribe", "confidence": 0.85}
INFO     {"event": "executing_unsubscribe_strategy", "strategy": "form", "dry_run": true}

✅ Workflow completed successfully!
📧 Emails processed: 5

📊 Decisions made:
  - abc123...: unsubscribe (confidence: 0.85)
  - def456...: keep (confidence: 0.92)
  - ghi789...: unsubscribe (confidence: 0.78)
  
🔄 Unsubscribe results:
  - abc123...: pending (dry_run)
  - ghi789...: pending (dry_run)
```

### **Test 5: Inspect Results**

```bash
# View the JSON results
cat test_results.json | python -m json.tool | head -50

# Check ChromaDB was created
ls -la ./data/chroma/
# Should see database files

# Check logs
tail -100 logs/app.log | grep "event"
```

### **Test 6: Test ChromaDB Persistence**

```bash
cat > test_memory.py << 'EOF'
#!/usr/bin/env python3
from src.memory.preference_repository import PreferenceRepository

print("🧠 Testing ChromaDB memory...")

# Initialize repository
repo = PreferenceRepository()

# Add a test preference
pref = repo.add_preference(
    description="Don't like promotional emails",
    topics=["sales", "promotions"],
    keywords=["discount", "offer", "sale"],
    preference_type="unsubscribe",
    strength=0.9
)

print(f"✅ Added preference: {pref.preference_id}")

# Find similar preferences
results = repo.find_similar_preferences("emails about discounts", top_k=5)
print(f"✅ Found {len(results)} similar preferences")

# Check counts
print(f"✅ Total preferences: {repo.get_preference_count()}")
print(f"✅ Total feedback: {repo.get_feedback_count()}")

print("\n✅ Memory test successful!")
EOF

python test_memory.py
```

---

## Part 4: Full System Test (Non-Dry-Run) - OPTIONAL

**⚠️ WARNING:** This will actually attempt to unsubscribe from emails!

**Only proceed if:**
- ✅ You're using a test Gmail account
- ✅ You've verified dry-run works perfectly
- ✅ You're ready to test real unsubscribes

```bash
# Test with just 1 email first
python src/main.py run --max-emails 1

# If successful, try more
python src/main.py run --max-emails 5
```

---

## 🎯 **Success Checklist**

After completing all tests, you should have:

- ✅ Gmail MCP Server authenticated and working
- ✅ MCP client can fetch emails
- ✅ Individual agents work (EmailReader, Classifier)
- ✅ ChromaDB stores preferences locally
- ✅ Dry-run workflow completes successfully
- ✅ Logs show proper execution flow
- ✅ JSON output contains decisions and results

---

## 🐛 **Troubleshooting**

### **Error: "No module named 'src'"**
```bash
cd /Users/christian2/fun/unsubscriber-agent
source venv/bin/activate
```

### **Error: "OPENROUTER_API_KEY not found"**
```bash
# Check .env file exists
cat .env | grep OPENROUTER_API_KEY

# If empty, add your key
echo "OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY" >> .env
```

### **Error: "MCP Server failed to start"**
```bash
# Test MCP server directly
cd /Users/christian2/fun/Gmail-MCP-Server
node index.js
# Should start without errors

# Check token exists
ls ~/.gmail-mcp/token.json

# If missing, re-authenticate
node setup.js
```

### **Error: "ChromaDB directory not writable"**
```bash
mkdir -p ./data/chroma
chmod 755 ./data/chroma
```

### **Error: "Rate limit exceeded"**
- OpenRouter free tier has limits
- Wait a few minutes between tests
- Or upgrade to paid tier

---

## 📚 **Next Steps**

After successful testing:

1. **Review decisions:**
   ```bash
   cat test_results.json | jq '.decisions'
   ```

2. **Adjust models** (if needed):
   - Edit `.env` to use different models
   - See `env.example` for options

3. **Monitor with Langfuse** (optional):
   - Set `LANGFUSE_ENABLED=true` in `.env`
   - Add Langfuse keys
   - View traces at https://cloud.langfuse.com

4. **Run in Docker** (production):
   - See `DOCKER_GUIDE.md` for containerized setup

5. **Process real emails:**
   - Remove `--dry-run` flag
   - Start with `--max-emails 1`
   - Gradually increase

---

## 🎊 **You're Done!**

Your email unsubscriber agent is now fully set up and tested!

For questions, check:
- `README.md` - Main documentation
- `FAQ.md` - Common questions
- `SECURITY.md` - Security details
- `CODE_WALKTHROUGH.md` - Code structure

