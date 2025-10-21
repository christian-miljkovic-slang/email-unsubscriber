import pytest
from unittest.mock import Mock, patch
from src.tools.computer_use import ComputerUseTool
from src.schemas.base import ToolResult


class TestComputerUseTool:
    @pytest.fixture
    def computer_tool(self):
        return ComputerUseTool(display_width=1920, display_height=1080)
    
    def test_tool_initialization(self, computer_tool):
        assert computer_tool.display_width == 1920
        assert computer_tool.display_height == 1080
    
    @patch('PIL.ImageGrab.grab')
    def test_screenshot_action(self, mock_grab, computer_tool):
        mock_image = Mock()
        mock_grab.return_value = mock_image
        
        result = computer_tool.execute_action("screenshot")
        
        assert result.tool_name == "computer_use"
        assert isinstance(result, ToolResult)
    
    @patch('pyautogui.moveTo')
    def test_mouse_move_action(self, mock_moveto, computer_tool):
        result = computer_tool.execute_action("mouse_move", x=100, y=200)
        
        assert result.success is True
        assert result.result["x"] == 100
        assert result.result["y"] == 200
    
    @patch('pyautogui.click')
    def test_click_action(self, mock_click, computer_tool):
        result = computer_tool.execute_action("click", x=500, y=300, button="left")
        
        assert result.success is True
        assert result.result["button"] == "left"
    
    @patch('pyautogui.write')
    def test_type_action(self, mock_write, computer_tool):
        result = computer_tool.execute_action("type", text="Hello World")
        
        assert result.success is True
        assert result.result["text"] == "Hello World"
    
    @patch('pyautogui.press')
    def test_key_action(self, mock_press, computer_tool):
        result = computer_tool.execute_action("key", key="enter")
        
        assert result.success is True
        assert result.result["key"] == "enter"
    
    def test_unknown_action(self, computer_tool):
        result = computer_tool.execute_action("unknown_action")
        
        assert result.success is False
        assert "Unknown action" in result.error

