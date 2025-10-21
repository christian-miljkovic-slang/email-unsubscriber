from typing import Dict, Any, Optional, List, Tuple
import time
import webbrowser
import json

from src.schemas.email import Email, UnsubscribeMethod
from src.schemas.unsubscribe import UnsubscribeStrategy, UnsubscribeStatus, UnsubscribeResult, UnsubscribeStep
from src.tools.computer_use import ComputerUseTool
from src.models.anthropic_provider import AnthropicProvider
from src.utils.config import settings
from src.utils.logging import get_logger


logger = get_logger(__name__)


COMPUTER_USE_SYSTEM_PROMPT = """You are an unsubscribe automation assistant using computer control to navigate web pages.

IMPORTANT: You MUST navigate through the COMPLETE unsubscribe flow:
1. Take screenshot → see current page state
2. Find and click "Unsubscribe" button/link
3. Take screenshot → see what loaded
4. If there's a form, fill it out (email confirmation, reason, etc.)
5. Find and click final confirmation button ("Confirm", "Submit", "Yes, unsubscribe")
6. Take screenshot → verify success message appears

Continue looping through steps until you see confirmation like:
- "You have been unsubscribed"
- "Subscription cancelled successfully"  
- "You will no longer receive emails"

Safety rules:
- NEVER use mailto links or send emails
- If CAPTCHA appears, immediately report it and stop
- Validate coordinates are within screen bounds before clicking
- Take screenshots before critical actions (clicking submit buttons)
- If you're uncertain, describe what you see

Be patient and thorough - complete the entire flow."""


class UnsubscribeStrategyExecutor:
    def __init__(self):
        self.computer_tool = ComputerUseTool()
        
        # Extract actual Anthropic model name
        model_string = settings.models.unsubscribe_model
        
        # Handle different model formats:
        # - "anthropic/claude-3-5-sonnet-20241022" -> "claude-3-5-sonnet-20241022"
        # - "openrouter/anthropic/claude-3.5-sonnet" -> "claude-3.5-sonnet"
        # - "claude-3-5-sonnet-20241022" -> "claude-3-5-sonnet-20241022"
        if '/' in model_string:
            actual_model = model_string.split('/')[-1]  # Get last part after /
        else:
            actual_model = model_string
        
        logger.info("computer_use_model_init", 
                   configured_model=model_string, 
                   actual_model=actual_model)
        
        self.computer_use_model = AnthropicProvider(model=actual_model)
        self.max_steps = 15
        self.display_width = 1920
        self.display_height = 1080
    
    def execute(self, email: Email, dry_run: bool = False) -> UnsubscribeResult:
        if not email.unsubscribe_info or email.unsubscribe_info.method == UnsubscribeMethod.NONE:
            return UnsubscribeResult(
                email_id=email.id,
                sender_email=email.sender_email,
                strategy=UnsubscribeStrategy.UNKNOWN,
                status=UnsubscribeStatus.FAILED,
                error_message="No unsubscribe method found"
            )
        
        strategy = self._determine_strategy(email)
        
        logger.info("executing_unsubscribe_strategy", email_id=email.id, strategy=strategy.value, dry_run=dry_run)
        
        if dry_run:
            return UnsubscribeResult(
                email_id=email.id,
                sender_email=email.sender_email,
                strategy=strategy,
                status=UnsubscribeStatus.PENDING,
                metadata={"dry_run": True}
            )
        
        if strategy == UnsubscribeStrategy.MAILTO:
            return self._handle_mailto(email)
        elif strategy == UnsubscribeStrategy.ONECLICKLINK:
            return self._execute_with_computer_use(email, is_one_click=True)
        elif strategy == UnsubscribeStrategy.FORM or strategy == UnsubscribeStrategy.PREFERENCE_CENTER:
            return self._execute_with_computer_use(email, is_one_click=False)
        else:
            return UnsubscribeResult(
                email_id=email.id,
                sender_email=email.sender_email,
                strategy=strategy,
                status=UnsubscribeStatus.REQUIRES_HUMAN,
                requires_human_intervention=True,
                human_intervention_reason=f"Strategy {strategy.value} requires manual handling"
            )
    
    def _determine_strategy(self, email: Email) -> UnsubscribeStrategy:
        if not email.unsubscribe_info:
            return UnsubscribeStrategy.UNKNOWN
        
        method = email.unsubscribe_info.method
        
        if method == UnsubscribeMethod.MAILTO:
            return UnsubscribeStrategy.MAILTO
        elif method == UnsubscribeMethod.LIST_UNSUBSCRIBE:
            return UnsubscribeStrategy.ONECLICKLINK
        elif method == UnsubscribeMethod.LINK:
            link = email.unsubscribe_info.value.lower()
            if "preferences" in link or "settings" in link:
                return UnsubscribeStrategy.PREFERENCE_CENTER
            else:
                return UnsubscribeStrategy.FORM
        elif method == UnsubscribeMethod.REPLY:
            return UnsubscribeStrategy.REPLY
        else:
            return UnsubscribeStrategy.UNKNOWN
    
    def _handle_mailto(self, email: Email) -> UnsubscribeResult:
        result = UnsubscribeResult(
            email_id=email.id,
            sender_email=email.sender_email,
            strategy=UnsubscribeStrategy.MAILTO,
            status=UnsubscribeStatus.REQUIRES_HUMAN,
            requires_human_intervention=True,
            human_intervention_reason="Mailto links require sending an email. Please unsubscribe manually or check if there's a web link in the email body."
        )
        
        mailto_address = email.unsubscribe_info.value
        
        step = UnsubscribeStep(
            step_number=1,
            action="detected_mailto",
            parameters={"mailto": mailto_address},
            success=True,
            result=f"Found mailto unsubscribe: {mailto_address}. Not executing to avoid sending email. Check email body for alternative web link."
        )
        
        result.steps.append(step)
        return result
    
    def _execute_with_computer_use(self, email: Email, is_one_click: bool = False) -> UnsubscribeResult:
        strategy = UnsubscribeStrategy.ONECLICKLINK if is_one_click else UnsubscribeStrategy.FORM
        
        result = UnsubscribeResult(
            email_id=email.id,
            sender_email=email.sender_email,
            strategy=strategy,
            status=UnsubscribeStatus.PENDING
        )
        
        unsubscribe_link = email.unsubscribe_info.value
        
        step1 = UnsubscribeStep(
            step_number=1,
            action="open_browser",
            parameters={"url": unsubscribe_link}
        )
        
        try:
            webbrowser.open(unsubscribe_link)
            step1.success = True
            step1.result = f"Opened browser to: {unsubscribe_link}"
            result.steps.append(step1)
            
            time.sleep(3)
            
            conversation_history = []
            
            initial_instruction = f"""I need to unsubscribe from emails from {email.sender_email}.
I've opened the unsubscribe page at {unsubscribe_link}.

Your task: Navigate through the COMPLETE unsubscribe process.

Steps you MUST complete:
1. Take a screenshot to see the page
2. Find and click the unsubscribe button/link  
3. Take another screenshot after clicking
4. If a form appears, fill it out (may ask for email: {email.from_address.email})
5. Find and click the FINAL confirmation button
6. Take a final screenshot to verify success

Look for these confirmation messages:
- "You have been unsubscribed"
- "Subscription cancelled"  
- "You will no longer receive emails"
- "Successfully unsubscribed"

IMPORTANT: Don't stop until you see a confirmation message! Continue through ALL steps.

If you see a CAPTCHA or reCAPTCHA, immediately tell me "CAPTCHA detected" and stop.

Start by taking a screenshot."""
            
            conversation_history.append({
                "role": "user",
                "content": initial_instruction
            })
            
            for step_num in range(2, self.max_steps + 1):
                logger.info("computer_use_iteration", email_id=email.id, step=step_num)
                
                # Prevent token overflow by removing old screenshots from conversation history
                # Screenshots are base64 encoded and can be 50K+ tokens each!
                # Keep only the last 4 messages (2 recent turns with full screenshots)
                if len(conversation_history) > 5:  # Initial + 4 recent messages
                    cleaned_history = [conversation_history[0]]  # Keep initial instruction
                    
                    # Remove screenshots from older messages
                    for msg in conversation_history[1:-4]:
                        if msg["role"] == "user" and isinstance(msg.get("content"), list):
                            cleaned_content = []
                            for item in msg["content"]:
                                if item.get("type") == "tool_result":
                                    content = item.get("content", "")
                                    # Replace large base64 screenshots with placeholder
                                    if isinstance(content, str) and len(content) > 1000:
                                        cleaned_content.append({
                                            **item,
                                            "content": "[Screenshot removed to save tokens]"
                                        })
                                    else:
                                        cleaned_content.append(item)
                                else:
                                    cleaned_content.append(item)
                            cleaned_history.append({"role": msg["role"], "content": cleaned_content})
                        else:
                            cleaned_history.append(msg)
                    
                    # Keep last 4 messages with full screenshots
                    cleaned_history.extend(conversation_history[-4:])
                    conversation_history = cleaned_history
                    logger.info("cleaned_old_screenshots", 
                               messages_kept=len(conversation_history))
                
                response = self.computer_use_model.chat_with_computer_use(
                    messages=conversation_history,
                    system=COMPUTER_USE_SYSTEM_PROMPT,
                    temperature=0.7,
                    max_tokens=4096,
                    display_width=self.display_width,
                    display_height=self.display_height
                )
                
                if response["stop_reason"] == "end_turn" and not response["tool_calls"]:
                    response_text = response.get("text", "")
                    
                    if any(indicator in response_text.lower() for indicator in [
                        "unsubscribed", "cancelled", "removed", "will no longer", 
                        "successfully unsubscribed", "subscription has been", "no longer receive"
                    ]):
                        result.status = UnsubscribeStatus.SUCCESS
                        result.success_indicators.append("Confirmation message detected in response")
                    else:
                        result.status = UnsubscribeStatus.REQUIRES_HUMAN
                        result.requires_human_intervention = True
                        result.human_intervention_reason = "Claude stopped but no clear confirmation message"
                    
                    step = UnsubscribeStep(
                        step_number=step_num,
                        action="completion",
                        parameters={},
                        success=True,
                        result=response_text
                    )
                    result.steps.append(step)
                    break
                
                response_text = response.get("text", "")
                if "captcha" in response_text.lower() or "recaptcha" in response_text.lower():
                    result.status = UnsubscribeStatus.CAPTCHA_DETECTED
                    result.requires_human_intervention = True
                    result.human_intervention_reason = "CAPTCHA detected, human verification required"
                    
                    step = UnsubscribeStep(
                        step_number=step_num,
                        action="captcha_detected",
                        parameters={},
                        success=False,
                        result="CAPTCHA detected"
                    )
                    result.steps.append(step)
                    break
                
                conversation_history.append({
                    "role": "assistant",
                    "content": response["content_blocks"]
                })
                
                tool_results = []
                
                for tool_call in response["tool_calls"]:
                    tool_name = tool_call["name"]
                    tool_input = tool_call["input"]
                    
                    action_type = tool_input.get("action", "unknown") if tool_name == "computer" else tool_name
                    
                    step = UnsubscribeStep(
                        step_number=step_num,
                        action=f"{tool_name}:{action_type}",
                        parameters=tool_input
                    )
                    
                    tool_result_content, is_error = self._execute_computer_tool(tool_name, tool_input)
                    step.success = not is_error
                    step.result = str(tool_result_content)
                    
                    result.steps.append(step)
                    
                    if tool_name == "computer" and tool_input.get("action") == "screenshot":
                        if isinstance(tool_result_content, str) and len(tool_result_content) > 100:
                            result.screenshot_paths.append(f"screenshot_step_{step_num}")
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call["id"],
                        "content": tool_result_content,
                        "is_error": is_error
                    })
                
                conversation_history.append({
                    "role": "user",
                    "content": tool_results
                })
            
            if result.status != UnsubscribeStatus.SUCCESS and result.status != UnsubscribeStatus.CAPTCHA_DETECTED:
                if len(result.steps) >= self.max_steps:
                    result.status = UnsubscribeStatus.REQUIRES_HUMAN
                    result.requires_human_intervention = True
                    result.human_intervention_reason = f"Max steps ({self.max_steps}) reached without completion"
                else:
                    result.status = UnsubscribeStatus.SUCCESS
                    result.success_indicators.append("Process completed within step limit")
        
        except Exception as e:
            logger.error("computer_use_unsubscribe_failed", email_id=email.id, error=str(e))
            result.status = UnsubscribeStatus.FAILED
            result.error_message = str(e)
        
        return result
    
    def _execute_computer_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
        if tool_name == "computer":
            action = tool_input.get("action")
            
            if action == "screenshot":
                screenshot_result = self.computer_tool.execute_action("screenshot")
                if screenshot_result.success and screenshot_result.result:
                    return screenshot_result.result, False
                else:
                    error_msg = screenshot_result.error or "Unknown screenshot error"
                    return f"Failed to capture screenshot: {error_msg}", True
            
            elif action == "mouse_move":
                coord = tool_input.get("coordinate", [0, 0])
                if not self._validate_coordinates(coord):
                    return f"Coordinates ({coord[0]}, {coord[1]}) are outside display bounds ({self.display_width}x{self.display_height})", True
                
                move_result = self.computer_tool.execute_action("mouse_move", x=coord[0], y=coord[1])
                if move_result.success:
                    return f"Moved mouse to ({coord[0]}, {coord[1]})", False
                else:
                    return f"Failed to move mouse: {move_result.error}", True
            
            elif action == "left_click":
                coord = tool_input.get("coordinate")
                if coord and not self._validate_coordinates(coord):
                    return f"Coordinates ({coord[0]}, {coord[1]}) are outside display bounds", True
                
                click_params = {"button": "left"}
                if coord:
                    click_params.update({"x": coord[0], "y": coord[1]})
                
                click_result = self.computer_tool.execute_action("click", **click_params)
                time.sleep(0.5)
                
                if click_result.success:
                    return f"Clicked left button at {coord if coord else 'current position'}", False
                else:
                    return f"Failed to click: {click_result.error}", True
            
            elif action == "right_click":
                coord = tool_input.get("coordinate")
                if coord and not self._validate_coordinates(coord):
                    return f"Coordinates out of bounds", True
                
                click_params = {"button": "right"}
                if coord:
                    click_params.update({"x": coord[0], "y": coord[1]})
                
                click_result = self.computer_tool.execute_action("click", **click_params)
                if click_result.success:
                    return f"Right-clicked at {coord if coord else 'current position'}", False
                else:
                    return f"Failed to right-click: {click_result.error}", True
            
            elif action == "double_click":
                coord = tool_input.get("coordinate")
                if coord and not self._validate_coordinates(coord):
                    return f"Coordinates out of bounds", True
                
                return "Double-click requires left_click twice with small delay", True
            
            elif action == "type":
                text = tool_input.get("text", "")
                if not text:
                    return "No text provided to type", True
                
                type_result = self.computer_tool.execute_action("type", text=text)
                time.sleep(0.3)
                
                if type_result.success:
                    text_preview = text[:50] + ('...' if len(text) > 50 else '')
                    return f"Typed: {text_preview}", False
                else:
                    return f"Failed to type text: {type_result.error}", True
            
            elif action == "key":
                key_name = tool_input.get("text", "")
                if not key_name:
                    return "No key provided", True
                
                key_result = self.computer_tool.execute_action("key", key=key_name)
                time.sleep(0.2)
                
                if key_result.success:
                    return f"Pressed key: {key_name}", False
                else:
                    return f"Failed to press key: {key_result.error}", True
            
            elif action in ["scroll_up", "scroll_down", "scroll_left", "scroll_right"]:
                direction = action.replace("scroll_", "")
                scroll_result = self.computer_tool.execute_action("scroll", direction=direction, amount=100)
                time.sleep(0.3)
                
                if scroll_result.success:
                    return f"Scrolled {direction}", False
                else:
                    return f"Failed to scroll: {scroll_result.error}", True
            
            elif action == "cursor_position":
                return json.dumps({"x": 0, "y": 0}), False
            
            elif action == "left_click_drag":
                start_coord = tool_input.get("start_coordinate", [0, 0])
                end_coord = tool_input.get("end_coordinate", [0, 0])
                if not self._validate_coordinates(start_coord) or not self._validate_coordinates(end_coord):
                    return "Drag coordinates out of bounds", True
                return "Drag not yet fully implemented", True
            
            else:
                return f"Unknown computer action: {action}. Valid actions: screenshot, mouse_move, left_click, right_click, type, key, scroll_up/down/left/right", True
        
        elif tool_name == "bash":
            return "Bash tool is disabled for security. Please use only computer tool for browser navigation.", True
        
        elif tool_name == "str_replace_editor":
            return "Text editor tool not needed for unsubscribe process. Use computer tool instead.", True
        
        else:
            return f"Unknown tool: {tool_name}. Only 'computer' tool is available.", True
    
    def _validate_coordinates(self, coord: List[int]) -> bool:
        if not coord or len(coord) != 2:
            return False
        x, y = coord
        return 0 <= x <= self.display_width and 0 <= y <= self.display_height
