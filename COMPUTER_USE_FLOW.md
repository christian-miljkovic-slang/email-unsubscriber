# 🖥️ Computer-Use Agent Flow

## How the Unsubscribe Agent Loops to Complete Multi-Step Flows

Based on [Anthropic's computer-use documentation](https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool), here's how our agent navigates complex unsubscribe flows.

---

## 🔄 The Agent Loop

### Overview
```
User → UnsubscribeAgent → Computer-Use Loop → Success/CAPTCHA/Human
                              ↓
                    ┌─────────────────────┐
                    │  1. Send Message    │
                    │  2. Get Tool Calls  │
                    │  3. Execute Tools   │
                    │  4. Return Results  │
                    │  5. Repeat (max 15) │
                    └─────────────────────┘
```

---

## 📊 Detailed Flow: Multi-Step Unsubscribe

### **Scenario**: Newsletter requires Link → Form → Confirm Button

```
Step 1: Initial Setup
─────────────────────────────────────────────────────────────
User calls:
  unsubscribe_agent.unsubscribe(email)
      ↓
  UnsubscribeStrategyExecutor._execute_with_computer_use()
      ↓
  Opens browser: webbrowser.open("https://newsletter.com/unsubscribe?token=xyz")
      ↓
  Wait 3 seconds for page load
      ↓
  Create conversation_history = []


Step 2: Send Initial Instruction
─────────────────────────────────────────────────────────────
Python sends to Claude:
{
  "role": "user",
  "content": "I need to unsubscribe from newsletter@example.com.
              Take a screenshot and complete the unsubscribe process."
}

conversation_history.append(initial_instruction)


┌──────────────────────────────────────────────────────────┐
│                    AGENT LOOP STARTS                      │
│                  (Iteration 1 of 15)                     │
└──────────────────────────────────────────────────────────┘

Step 3: Claude Responds (Iteration 1)
─────────────────────────────────────────────────────────────
Claude API Call:
  response = client.beta.messages.create(
    model="claude-sonnet-4-5",
    messages=conversation_history,
    tools=[computer_20250124, ...],
    betas=["computer-use-2025-01-24"]
  )

Claude Returns:
{
  "stop_reason": "tool_use",
  "content": [
    {
      "type": "text",
      "text": "I'll help you unsubscribe. Let me take a screenshot first."
    },
    {
      "type": "tool_use",
      "id": "toolu_01A09q90qw90lq917835lq9",
      "name": "computer",
      "input": {
        "action": "screenshot"
      }
    }
  ]
}


Step 4: Python Appends Assistant Message
─────────────────────────────────────────────────────────────
conversation_history.append({
  "role": "assistant",
  "content": [
    {"type": "text", "text": "I'll help you unsubscribe..."},
    {"type": "tool_use", "id": "toolu_...", "name": "computer", ...}
  ]
})


Step 5: Python Executes Screenshot Tool
─────────────────────────────────────────────────────────────
Python calls:
  tool_result, is_error = _execute_computer_tool("computer", {"action": "screenshot"})
      ↓
  ComputerUseTool.execute_action("screenshot")
      ↓
  Takes screenshot of browser
      ↓
  Returns: base64_encoded_image


Step 6: Python Returns Tool Result to Claude
─────────────────────────────────────────────────────────────
conversation_history.append({
  "role": "user",
  "content": [
    {
      "type": "tool_result",
      "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
      "content": "data:image/png;base64,iVBORw0KGgoAAAANS...",
      "is_error": False
    }
  ]
})


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 2 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 7: Claude Analyzes Screenshot (Iteration 2)
─────────────────────────────────────────────────────────────
Claude API Call:
  response = client.beta.messages.create(
    messages=conversation_history,  # Now includes screenshot
    ...
  )

Claude Sees Screenshot and Returns:
{
  "stop_reason": "tool_use",
  "content": [
    {
      "type": "text",
      "text": "I can see the unsubscribe page. There's a button at coordinates (850, 450) that says 'Unsubscribe'. I'll click it."
    },
    {
      "type": "tool_use",
      "id": "toolu_01B10q91qw91lq918836lq0",
      "name": "computer",
      "input": {
        "action": "left_click",
        "coordinate": [850, 450]
      }
    }
  ]
}


Step 8: Python Executes Click
─────────────────────────────────────────────────────────────
Python calls:
  _execute_computer_tool("computer", {"action": "left_click", "coordinate": [850, 450]})
      ↓
  Validates coordinates (850, 450) within bounds ✅
      ↓
  ComputerUseTool.execute_action("click", x=850, y=450, button="left")
      ↓
  Returns: "Clicked left button at (850, 450)"


Step 9: Return Click Result
─────────────────────────────────────────────────────────────
conversation_history.append({
  "role": "user",
  "content": [{
    "type": "tool_result",
    "tool_use_id": "toolu_01B10q91qw91lq918836lq0",
    "content": "Clicked left button at (850, 450)",
    "is_error": False
  }]
})


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 3 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 10: Claude Takes Another Screenshot (Iteration 3)
─────────────────────────────────────────────────────────────
Claude Returns:
{
  "content": [
    {"type": "text", "text": "Good, I clicked. Now let me see what loaded."},
    {"type": "tool_use", "name": "computer", "input": {"action": "screenshot"}}
  ]
}

... execute screenshot, return result ...


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 4 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 11: Claude Sees Form (Iteration 4)
─────────────────────────────────────────────────────────────
Claude Sees Screenshot and Returns:
{
  "content": [
    {"type": "text", "text": "I see a form asking for email confirmation. There's an input field at (800, 500). I'll type the email."},
    {"type": "tool_use", "name": "computer", "input": {
      "action": "left_click",
      "coordinate": [800, 500]
    }}
  ]
}

... execute click, return result ...


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 5 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 12: Claude Types Email (Iteration 5)
─────────────────────────────────────────────────────────────
Claude Returns:
{
  "content": [
    {"type": "text", "text": "Now I'll type the email address."},
    {"type": "tool_use", "name": "computer", "input": {
      "action": "type",
      "text": "user@example.com"
    }}
  ]
}

... execute typing, return result ...


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 6 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 13: Claude Takes Screenshot (Iteration 6)
─────────────────────────────────────────────────────────────
Claude verifies email was typed, takes screenshot


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 7 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 14: Claude Clicks Confirm Button (Iteration 7)
─────────────────────────────────────────────────────────────
Claude Sees Screenshot and Returns:
{
  "content": [
    {"type": "text", "text": "Perfect! I can see a 'Confirm Unsubscribe' button at (850, 650). I'll click it."},
    {"type": "tool_use", "name": "computer", "input": {
      "action": "left_click",
      "coordinate": [850, 650]
    }}
  ]
}

... execute click, wait, return result ...


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 8 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 15: Claude Takes Final Screenshot (Iteration 8)
─────────────────────────────────────────────────────────────
Claude Returns:
{
  "content": [
    {"type": "text", "text": "Let me verify the unsubscribe was successful."},
    {"type": "tool_use", "name": "computer", "input": {"action": "screenshot"}}
  ]
}

... execute screenshot, return result ...


┌──────────────────────────────────────────────────────────┐
│                    ITERATION 9 STARTS                     │
└──────────────────────────────────────────────────────────┘

Step 16: Claude Confirms Success (Iteration 9)
─────────────────────────────────────────────────────────────
Claude Sees Screenshot and Returns:
{
  "stop_reason": "end_turn",  # ⬅️ No more tool calls!
  "content": [
    {"type": "text", "text": "Success! I can see the confirmation message: 'You have been successfully unsubscribed from our mailing list.' The process is complete."}
  ]
}

Python detects:
  - stop_reason == "end_turn"
  - no tool_calls
  - text contains "successfully unsubscribed"

Result:
  status = UnsubscribeStatus.SUCCESS ✅
  success_indicators = ["Confirmation message detected"]


END OF LOOP
─────────────────────────────────────────────────────────────
Total: 9 iterations
Steps: open_browser + 8 computer-use actions
Screenshots: 3 taken
Status: SUCCESS ✅
```

---

## 🎯 Key Implementation Details

### **1. Proper Message Format** (Per Anthropic Docs)

```python
# ✅ CORRECT: Full assistant message with content blocks
conversation_history.append({
    "role": "assistant",
    "content": [
        {"type": "text", "text": "I'll click the button"},
        {"type": "tool_use", "id": "toolu_...", "name": "computer", "input": {...}}
    ]
})

# ❌ WRONG: Just text
conversation_history.append({
    "role": "assistant",
    "content": "I'll click the button"  # Missing tool_use blocks!
})
```

### **2. Tool Result Format**

```python
# ✅ CORRECT: Structured tool result
{
    "type": "tool_result",
    "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
    "content": "base64_screenshot_data",  # Or action result
    "is_error": False
}

# With error:
{
    "type": "tool_result",
    "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
    "content": "Coordinates out of bounds",
    "is_error": True  # ⬅️ Tells Claude it failed
}
```

### **3. Beta Header** (Required!)

```python
response = client.beta.messages.create(  # ⬅️ Note: .beta
    model="claude-sonnet-4-5",
    messages=conversation_history,
    tools=[computer_tool],
    betas=["computer-use-2025-01-24"]  # ⬅️ Required for Claude 4/Sonnet 3.7
)
```

### **4. Tool Version**

```python
# ✅ CORRECT: Latest version for Claude 4/Sonnet 3.7
{
    "type": "computer_20250124",  # ⬅️ New version
    "name": "computer",
    "display_width_px": 1920,
    "display_height_px": 1080,
    "display_number": 1
}

# ❌ WRONG: Old version
{
    "type": "computer_20241022",  # Old, deprecated
    ...
}
```

---

## 🛡️ Safety Features

### **1. CAPTCHA Detection**
```python
# In every iteration, check Claude's response
if "captcha" in response["text"].lower():
    result.status = UnsubscribeStatus.CAPTCHA_DETECTED
    result.requires_human_intervention = True
    break  # Stop immediately
```

### **2. Coordinate Validation**
```python
def _validate_coordinates(self, coord):
    x, y = coord
    return 0 <= x <= 1920 and 0 <= y <= 1080

# Before clicking:
if not self._validate_coordinates(coord):
    return "Coordinates out of bounds", True  # is_error=True
```

### **3. Max Iterations**
```python
for step_num in range(2, self.max_steps + 1):  # Max 15 steps
    # ... loop

# If reaches max:
result.status = UnsubscribeStatus.REQUIRES_HUMAN
result.human_intervention_reason = "Max steps reached"
```

### **4. Action Delays**
```python
# After critical actions, add delays
click_result = self.computer_tool.execute_action("click", ...)
time.sleep(0.5)  # Let UI update

type_result = self.computer_tool.execute_action("type", ...)
time.sleep(0.3)  # Let characters register
```

---

## 🎬 Example: Real Flow

### **Newsletter: Substack-style**

```
Iteration 1:
  Claude: screenshot → sees "Unsubscribe" button at (800, 600)

Iteration 2:
  Claude: left_click(800, 600) → clicks button
  
Iteration 3:
  Claude: screenshot → sees "Are you sure?" page
  
Iteration 4:
  Claude: looks for confirm button, finds at (850, 700)
  
Iteration 5:
  Claude: left_click(850, 700) → clicks confirm
  
Iteration 6:
  Claude: screenshot → sees success message
  
Iteration 7:
  Claude: "Successfully unsubscribed!" → end_turn
  
Python: Detects success, returns UnsubscribeStatus.SUCCESS ✅
```

### **Complex: E-commerce Site**

```
Iteration 1:
  Claude: screenshot → sees unsubscribe page
  
Iteration 2:
  Claude: left_click on "Manage Subscriptions" button
  
Iteration 3:
  Claude: screenshot → sees form asking for email
  
Iteration 4:
  Claude: left_click(600, 400) → clicks email field
  
Iteration 5:
  Claude: type("user@example.com") → enters email
  
Iteration 6:
  Claude: screenshot → verifies email entered
  
Iteration 7:
  Claude: scroll_down → finds checkboxes
  
Iteration 8:
  Claude: left_click(550, 600) → unchecks "Daily Newsletter"
  
Iteration 9:
  Claude: left_click(550, 650) → unchecks "Promotional Emails"
  
Iteration 10:
  Claude: scroll_down → finds Save button
  
Iteration 11:
  Claude: left_click(800, 900) → clicks "Save Preferences"
  
Iteration 12:
  Claude: screenshot → sees "Preferences saved" message
  
Iteration 13:
  Claude: "Preferences saved successfully!" → end_turn
  
Python: Detects "saved successfully", returns SUCCESS ✅
```

---

## 💬 Conversation History Structure

After 4 iterations, history looks like:

```python
conversation_history = [
    # Initial instruction
    {"role": "user", "content": "Unsubscribe from..."},
    
    # Iteration 1
    {"role": "assistant", "content": [text + tool_use(screenshot)]},
    {"role": "user", "content": [tool_result(screenshot_b64)]},
    
    # Iteration 2
    {"role": "assistant", "content": [text + tool_use(click)]},
    {"role": "user", "content": [tool_result("Clicked at...")]},
    
    # Iteration 3
    {"role": "assistant", "content": [text + tool_use(screenshot)]},
    {"role": "user", "content": [tool_result(screenshot_b64)]},
    
    # Iteration 4
    {"role": "assistant", "content": [text + tool_use(type)]},
    {"role": "user", "content": [tool_result("Typed: ...")]},
]
```

Claude has **full context** of all previous actions and screenshots!

---

## 🚫 What We DON'T Do

### **1. mailto Links**
```python
if strategy == UnsubscribeStrategy.MAILTO:
    return UnsubscribeResult(
        status=UnsubscribeStatus.REQUIRES_HUMAN,
        human_intervention_reason="Mailto requires sending email - not automated"
    )
# ✅ No emails sent!
```

### **2. Bash Commands**
```python
if tool_name == "bash":
    return "Bash tool disabled for security", True
# ✅ No shell access!
```

### **3. Dangerous Actions**
```python
# Coordinates validated before every click
if not self._validate_coordinates(coord):
    return "Coordinates out of bounds", True
# ✅ Can't click outside screen!
```

---

## 📈 Success Detection

```python
# Loop exits when:
if response["stop_reason"] == "end_turn" and not response["tool_calls"]:
    # Claude stopped using tools
    
    if any(keyword in response["text"].lower() for keyword in [
        "unsubscribed",
        "cancelled", 
        "successfully unsubscribed",
        "will no longer receive",
        "subscription has been cancelled"
    ]):
        result.status = UnsubscribeStatus.SUCCESS ✅
```

---

## 🎯 Summary

**The agent automatically:**
1. ✅ Opens the unsubscribe link
2. ✅ Takes screenshots to see the page
3. ✅ Clicks buttons and links
4. ✅ Fills out forms
5. ✅ Navigates multi-step flows
6. ✅ Verifies success messages
7. ✅ Detects CAPTCHAs and stops
8. ✅ Handles up to 15 steps
9. ❌ **Never sends emails** (mailto blocked)

**Claude controls:**
- What to click and where
- What to type in forms
- When to scroll
- When the task is complete

**Python controls:**
- The loop structure (max 15 iterations)
- Tool execution (actual mouse/keyboard)
- Safety validation (coordinates, errors)
- Result tracking and logging

This is the proper **agentic loop** following Anthropic's [computer-use best practices](https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool)! 🚀

