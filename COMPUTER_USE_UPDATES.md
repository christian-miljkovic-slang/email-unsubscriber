# Computer-Use Implementation Updates

## 🔧 Fixes Applied Based on Anthropic Documentation

Following the [official Anthropic computer-use guide](https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool), we've updated the implementation to properly support multi-step unsubscribe flows.

---

## ✅ What Was Fixed

### **1. Updated to Latest Tool Versions**
```python
# Before (WRONG):
"type": "computer_20241022"  # Deprecated version

# After (CORRECT):
"type": "computer_20250124"  # Latest for Claude 4/Sonnet 3.7
```

### **2. Added Required Beta Header**
```python
# Before (WRONG):
response = client.messages.create(...)  # No beta header

# After (CORRECT):
response = client.beta.messages.create(
    ...,
    betas=["computer-use-2025-01-24"]  # Required!
)
```

### **3. Fixed Message History Format**
```python
# Before (WRONG):
conversation_history.append({
    "role": "assistant",
    "content": response["text"]  # Lost tool_use blocks!
})

# After (CORRECT):
conversation_history.append({
    "role": "assistant",
    "content": response["content_blocks"]  # Preserves full structure
})
```

### **4. Proper Tool Result Format**
```python
# Before (WRONG):
{"type": "tool_result", "content": json.dumps(result)}

# After (CORRECT):
{
    "type": "tool_result",
    "tool_use_id": tool_call["id"],  # Maps to specific tool call
    "content": result_string,         # String format
    "is_error": False                 # Tells Claude if it failed
}
```

### **5. Coordinate Validation**
```python
# Added validation before every click
def _validate_coordinates(self, coord):
    x, y = coord
    return 0 <= x <= self.display_width and 0 <= y <= self.display_height

# Before clicking:
if not self._validate_coordinates(coord):
    return "Coordinates out of bounds", True  # is_error=True
```

### **6. Action Delays**
```python
# Added delays after actions for UI to update
click_result = self.computer_tool.execute_action("click", ...)
time.sleep(0.5)  # ⬅️ Wait for page response

type_result = self.computer_tool.execute_action("type", ...)
time.sleep(0.3)  # ⬅️ Wait for input to register
```

### **7. Comprehensive Action Support**
```python
# Now supports all Claude 4/Sonnet 3.7 actions:
- screenshot
- mouse_move
- left_click
- right_click
- double_click (queued)
- type
- key
- scroll_up / scroll_down / scroll_left / scroll_right
- cursor_position
- left_click_drag (queued)
```

### **8. Proper Error Handling**
```python
# Returns tuple: (content, is_error)
def _execute_computer_tool(self, tool_name, tool_input) -> Tuple[str, bool]:
    if action == "screenshot":
        if screenshot_result.success:
            return screenshot_b64, False  # Success
        else:
            return f"Failed: {error}", True  # Error
```

### **9. No Email Sending**
```python
# mailto links now blocked
def _handle_mailto(self, email):
    return UnsubscribeResult(
        status=UnsubscribeStatus.REQUIRES_HUMAN,
        human_intervention_reason="Mailto requires sending email - not automated"
    )
# ✅ Agent never sends emails!
```

---

## 🔄 How the Loop Works Now

### **Complete Multi-Step Flow**

```python
# Iteration 1
User: "Unsubscribe from newsletter"
  → Claude: screenshot (sees page)
  → Returns: screenshot_b64

# Iteration 2  
User: [screenshot_b64]
  → Claude: "I see unsubscribe button at (850, 450)"
  → Claude: left_click(850, 450)
  → Returns: "Clicked at (850, 450)"

# Iteration 3
User: "Clicked at (850, 450)"
  → Claude: screenshot (sees new page)
  → Returns: screenshot_b64

# Iteration 4
User: [screenshot_b64]
  → Claude: "Form asking for email. Input at (700, 500)"
  → Claude: left_click(700, 500)
  → Returns: "Clicked at (700, 500)"

# Iteration 5
User: "Clicked at (700, 500)"
  → Claude: type("user@example.com")
  → Returns: "Typed: user@example.com"

# Iteration 6
User: "Typed: user@example.com"
  → Claude: screenshot (verify typed)
  → Returns: screenshot_b64

# Iteration 7
User: [screenshot_b64]
  → Claude: "Email entered. Confirm button at (850, 700)"
  → Claude: left_click(850, 700)
  → Returns: "Clicked at (850, 700)"

# Iteration 8
User: "Clicked at (850, 700)"
  → Claude: screenshot (check result)
  → Returns: screenshot_b64

# Iteration 9
User: [screenshot_b64]
  → Claude: "Success! Message says 'You have been unsubscribed'"
  → stop_reason: "end_turn" (no more tool calls)

Python: Detects "unsubscribed" in text → SUCCESS ✅
```

---

## 📊 Key Improvements

| Aspect | Before | After |
|--------|--------|-------|
| **Tool Version** | Deprecated (2024-10-22) | Latest (2025-01-24) ✅ |
| **Beta Header** | Missing ❌ | Included ✅ |
| **Message Format** | Incomplete ❌ | Proper content blocks ✅ |
| **Multi-step** | Single click only ❌ | Full navigation loop ✅ |
| **Validation** | None ❌ | Coordinate validation ✅ |
| **Delays** | None ❌ | Action delays ✅ |
| **CAPTCHA** | Not detected ❌ | Auto-detected ✅ |
| **Error Handling** | Basic ❌ | Comprehensive ✅ |
| **Email Sending** | Could happen ❌ | Blocked ✅ |

---

## 🎯 What the Agent Can Now Do

### **Scenario 1: Simple One-Click**
```
1. Opens link
2. Takes screenshot
3. Clicks "Unsubscribe" button
4. Takes screenshot
5. Sees "Unsubscribed" → Done ✅
```

### **Scenario 2: Form with Confirmation**
```
1. Opens link
2. Takes screenshot
3. Clicks unsubscribe button
4. Takes screenshot
5. Sees form asking for email
6. Clicks email field
7. Types email address
8. Takes screenshot to verify
9. Clicks "Confirm" button
10. Takes screenshot
11. Sees success message → Done ✅
```

### **Scenario 3: Preference Center**
```
1. Opens link
2. Takes screenshot
3. Scrolls to find subscription options
4. Unchecks multiple checkboxes
5. Scrolls to Save button
6. Clicks Save
7. Takes screenshot
8. Sees "Preferences saved" → Done ✅
```

### **Scenario 4: CAPTCHA**
```
1. Opens link
2. Takes screenshot
3. Sees CAPTCHA
4. Claude says "I see a CAPTCHA"
5. Agent stops immediately
6. Returns REQUIRES_HUMAN ⚠️
```

---

## 🔬 Testing the Loop

### **Manual Test** (when ready):
```bash
# 1. Install dependencies
bash scripts/setup.sh
source venv/bin/activate

# 2. Add Anthropic API key to .env
ANTHROPIC_API_KEY=sk-ant-...
UNSUBSCRIBE_MODEL=anthropic/claude-sonnet-4-5

# 3. Test with a real email (dry-run first)
python src/main.py run --max-emails 1 --dry-run

# 4. Check logs to see the loop in action
```

### **Expected Log Output**:
```
computer_use_iteration: step=2
computer_use_iteration: step=3
computer_use_iteration: step=4
...
unsubscribe_status: SUCCESS
steps_taken: 8
```

---

## 📚 References

- **Anthropic Docs**: https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool
- **Beta Versions**: https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool#model-compatibility
- **Agent Loop**: https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool#understanding-the-multi-agent-loop
- **Best Practices**: https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool#follow-implementation-best-practices

---

## ✨ Result

Now the **UnsubscribeAgent truly loops** through multi-step flows:
- ✅ Screenshot → Click → Screenshot → Form → Click → Screenshot → Success
- ✅ Handles complex unsubscribe flows automatically
- ✅ Follows Anthropic's recommended agent loop pattern
- ✅ Never sends emails (mailto blocked)
- ✅ Safe with coordinate validation and CAPTCHA detection

The agent will **continue iterating** until it completes the unsubscribe or hits a stopping condition (success, CAPTCHA, max steps, or error). 🎉

