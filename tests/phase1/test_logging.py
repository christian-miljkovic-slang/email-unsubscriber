import pytest
import time
from src.utils.logging import get_logger, log_execution, log_errors, track_performance


class TestLogging:
    def test_get_logger(self):
        logger = get_logger("test_module")
        assert logger is not None
    
    def test_log_execution_decorator(self):
        @log_execution
        def sample_function(x, y):
            return x + y
        
        result = sample_function(2, 3)
        assert result == 5
    
    def test_log_errors_decorator_success(self):
        @log_errors
        def successful_function():
            return "success"
        
        result = successful_function()
        assert result == "success"
    
    def test_log_errors_decorator_failure(self):
        @log_errors
        def failing_function():
            raise ValueError("Test error")
        
        with pytest.raises(ValueError, match="Test error"):
            failing_function()
    
    def test_track_performance_decorator(self):
        @track_performance
        def timed_function():
            time.sleep(0.01)
            return "done"
        
        result = timed_function()
        assert result == "done"
    
    def test_combined_decorators(self):
        @log_execution
        @log_errors
        @track_performance
        def combined_function(value):
            return value * 2
        
        result = combined_function(5)
        assert result == 10

