import pytest
from datetime import datetime
from pathlib import Path
import tempfile
from src.memory.sender_repository import SenderRepository
from src.schemas.email import Email, EmailAddress
from src.schemas.classification import EmailCategory


class TestSenderRepository:
    @pytest.fixture
    def temp_storage(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            return f.name
    
    @pytest.fixture
    def sample_email(self):
        return Email(
            id="test1",
            subject="Test Email",
            from_address=EmailAddress(email="sender@example.com", name="Test Sender"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Test body",
            is_read=True
        )
    
    def test_repository_initialization(self, temp_storage):
        repo = SenderRepository(storage_path=temp_storage)
        assert len(repo.profiles) == 0
    
    def test_create_profile(self, temp_storage, sample_email):
        repo = SenderRepository(storage_path=temp_storage)
        profile = repo.create_profile(sample_email)
        
        assert profile.sender_email == "sender@example.com"
        assert profile.total_emails == 1
        assert profile.emails_read == 1
    
    def test_update_profile(self, temp_storage, sample_email):
        repo = SenderRepository(storage_path=temp_storage)
        
        profile1 = repo.update_profile(sample_email, EmailCategory.NEWSLETTER)
        assert profile1.total_emails == 1
        
        profile2 = repo.update_profile(sample_email, EmailCategory.NEWSLETTER)
        assert profile2.total_emails == 2
        assert EmailCategory.NEWSLETTER in profile2.common_categories
    
    def test_get_profile(self, temp_storage, sample_email):
        repo = SenderRepository(storage_path=temp_storage)
        repo.create_profile(sample_email)
        
        profile = repo.get_profile("sender@example.com")
        assert profile is not None
        assert profile.sender_email == "sender@example.com"
    
    def test_profile_persistence(self, temp_storage, sample_email):
        repo1 = SenderRepository(storage_path=temp_storage)
        repo1.create_profile(sample_email)
        
        repo2 = SenderRepository(storage_path=temp_storage)
        profile = repo2.get_profile("sender@example.com")
        
        assert profile is not None
        assert profile.sender_email == "sender@example.com"
    
    def test_engagement_score(self, temp_storage, sample_email):
        repo = SenderRepository(storage_path=temp_storage)
        profile = repo.create_profile(sample_email)
        
        assert profile.engagement_score >= 0.0
        assert profile.engagement_score <= 1.0
    
    def test_get_high_frequency_senders(self, temp_storage, sample_email):
        repo = SenderRepository(storage_path=temp_storage)
        profile = repo.create_profile(sample_email)
        profile.pattern.frequency_per_week = 10.0
        repo.profiles[sample_email.sender_email] = profile
        
        high_freq = repo.get_high_frequency_senders(threshold=5.0)
        assert len(high_freq) == 1

