import pytest
import tempfile
import shutil
from unittest.mock import patch
from src.memory.preference_repository import PreferenceRepository
from src.schemas.decision import DecisionType


class TestPreferenceRepository:
    @pytest.fixture
    def temp_chroma_path(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def preference_repo(self, temp_chroma_path):
        with patch('src.memory.vector_store.settings') as mock_settings:
            mock_settings.app.chroma_db_path = temp_chroma_path
            repo = PreferenceRepository()
            yield repo
    
    def test_add_preference(self, preference_repo):
        pref = preference_repo.add_preference(
            description="Don't like daily newsletters",
            topics=["news", "updates"],
            keywords=["daily", "newsletter"],
            preference_type="unsubscribe",
            strength=0.9
        )
        
        assert pref.preference_id is not None
        assert pref.preference_type == "unsubscribe"
        assert pref.strength == 0.9
    
    def test_find_similar_preferences(self, preference_repo):
        preference_repo.add_preference(
            description="Like tech articles",
            topics=["technology", "programming"],
            keywords=["code", "software"],
            preference_type="keep"
        )
        
        similar = preference_repo.find_similar_preferences(
            query="software development articles",
            top_k=5
        )
        
        assert isinstance(similar, list)
    
    def test_add_feedback(self, preference_repo):
        feedback = preference_repo.add_feedback(
            email_id="email123",
            sender_email="sender@example.com",
            original_decision=DecisionType.KEEP,
            is_correct=True,
            email_features={"category": "newsletter", "sender": "test"}
        )
        
        assert feedback.feedback_id is not None
        assert feedback.is_correct is True
    
    def test_find_similar_decisions(self, preference_repo):
        preference_repo.add_feedback(
            email_id="email1",
            sender_email="newsletter@example.com",
            original_decision=DecisionType.UNSUBSCRIBE,
            is_correct=True,
            email_features={"category": "newsletter", "frequency": "high"}
        )
        
        similar = preference_repo.find_similar_decisions(
            email_context="Email from newsletter@example.com",
            top_k=5
        )
        
        assert isinstance(similar, list)
    
    def test_learn_from_feedback(self, preference_repo):
        from src.schemas.decision import UserFeedback
        
        feedback = UserFeedback(
            feedback_id="fb1",
            email_id="email1",
            sender_email="spam@example.com",
            original_decision=DecisionType.KEEP,
            user_correction=DecisionType.UNSUBSCRIBE,
            is_correct=False
        )
        
        email_features = {
            "topics": ["promotions"],
            "keywords": ["sale", "discount"],
            "sender_domain": "example.com"
        }
        
        initial_count = preference_repo.get_preference_count()
        preference_repo.learn_from_feedback(feedback, email_features)
        
        assert preference_repo.get_preference_count() >= initial_count
