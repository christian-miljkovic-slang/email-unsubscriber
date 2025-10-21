import base64
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
import time

from src.schemas.base import ToolResult
from src.utils.logging import get_logger, log_errors, track_performance


logger = get_logger(__name__)


class ComputerUseTool:
    def __init__(self, display_width: int = 1920, display_height: int = 1080):
        self.display_width = display_width
        self.display_height = display_height
        self.screenshots_dir = Path("./data/screenshots")
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
    
    @track_performance
    @log_errors
    def execute_action(self, action: str, **params: Any) -> ToolResult:
        start_time = time.time()
        
        try:
            if action == "screenshot":
                result = self._take_screenshot()
                success = result is not None
            elif action == "mouse_move":
                x = params.get("x", 0)
                y = params.get("y", 0)
                result = self._mouse_move(x, y)
                success = True
            elif action == "click":
                x = params.get("x")
                y = params.get("y")
                button = params.get("button", "left")
                result = self._click(x, y, button)
                success = True
            elif action == "type":
                text = params.get("text", "")
                result = self._type_text(text)
                success = True
            elif action == "key":
                key = params.get("key", "")
                result = self._press_key(key)
                success = True
            elif action == "scroll":
                direction = params.get("direction", "down")
                amount = params.get("amount", 100)
                result = self._scroll(direction, amount)
                success = True
            else:
                result = None
                success = False
            
            return ToolResult(
                tool_name="computer_use",
                success=success,
                result=result,
                error=None if success else f"Unknown action: {action}",
                execution_time=time.time() - start_time
            )
        
        except Exception as e:
            logger.error("computer_use_action_failed", action=action, error=str(e))
            return ToolResult(
                tool_name="computer_use",
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _take_screenshot(self) -> Optional[str]:
        try:
            from PIL import ImageGrab
            
            screenshot = ImageGrab.grab()
            
            timestamp = int(time.time())
            screenshot_path = self.screenshots_dir / f"screenshot_{timestamp}.png"
            screenshot.save(screenshot_path)
            
            with open(screenshot_path, "rb") as f:
                screenshot_b64 = base64.b64encode(f.read()).decode()
            
            logger.info("screenshot_taken", path=str(screenshot_path))
            return screenshot_b64
        
        except Exception as e:
            logger.error("screenshot_failed", error=str(e))
            return None
    
    def _mouse_move(self, x: int, y: int) -> Dict[str, Any]:
        try:
            import pyautogui
            pyautogui.moveTo(x, y, duration=0.2)
            logger.info("mouse_moved", x=x, y=y)
            return {"x": x, "y": y}
        except Exception as e:
            logger.error("mouse_move_failed", error=str(e))
            return {"x": x, "y": y, "simulated": True}
    
    def _click(self, x: Optional[int], y: Optional[int], button: str = "left") -> Dict[str, Any]:
        try:
            import pyautogui
            
            if x is not None and y is not None:
                pyautogui.click(x, y, button=button)
            else:
                pyautogui.click(button=button)
            
            logger.info("clicked", x=x, y=y, button=button)
            return {"x": x, "y": y, "button": button}
        except Exception as e:
            logger.error("click_failed", error=str(e))
            return {"x": x, "y": y, "button": button, "simulated": True}
    
    def _type_text(self, text: str) -> Dict[str, Any]:
        try:
            import pyautogui
            pyautogui.write(text, interval=0.05)
            logger.info("text_typed", length=len(text))
            return {"text": text, "length": len(text)}
        except Exception as e:
            logger.error("type_text_failed", error=str(e))
            return {"text": text, "simulated": True}
    
    def _press_key(self, key: str) -> Dict[str, Any]:
        try:
            import pyautogui
            pyautogui.press(key)
            logger.info("key_pressed", key=key)
            return {"key": key}
        except Exception as e:
            logger.error("press_key_failed", error=str(e))
            return {"key": key, "simulated": True}
    
    def _scroll(self, direction: str, amount: int) -> Dict[str, Any]:
        try:
            import pyautogui
            scroll_amount = amount if direction == "down" else -amount
            pyautogui.scroll(scroll_amount)
            logger.info("scrolled", direction=direction, amount=amount)
            return {"direction": direction, "amount": amount}
        except Exception as e:
            logger.error("scroll_failed", error=str(e))
            return {"direction": direction, "amount": amount, "simulated": True}

