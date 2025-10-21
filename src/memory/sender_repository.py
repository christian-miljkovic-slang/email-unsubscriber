import json
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

from src.schemas.classification import SenderProfile, SenderPattern, EmailCategory
from src.schemas.email import Email
from src.utils.logging import get_logger
from src.utils.email_parser import extract_email_domain
from src.utils.config import settings


logger = get_logger(__name__)


class SenderRepository:
    def __init__(self, storage_path: Optional[str] = None):
        if storage_path is None:
            storage_path = f"{settings.app.chroma_db_path}/sender_profiles.json"
        
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.profiles: Dict[str, SenderProfile] = {}
        self._load_profiles()
    
    def _load_profiles(self) -> None:
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    for email, profile_data in data.items():
                        profile_data['first_seen'] = datetime.fromisoformat(profile_data['first_seen'])
                        profile_data['last_seen'] = datetime.fromisoformat(profile_data['last_seen'])
                        
                        if 'pattern' in profile_data and profile_data['pattern']:
                            profile_data['pattern'] = SenderPattern(**profile_data['pattern'])
                        
                        if 'common_categories' in profile_data:
                            profile_data['common_categories'] = [
                                EmailCategory(cat) for cat in profile_data['common_categories']
                            ]
                        
                        self.profiles[email] = SenderProfile(**profile_data)
                
                logger.info("sender_profiles_loaded", count=len(self.profiles))
            except Exception as e:
                logger.error("load_profiles_failed", error=str(e))
                self.profiles = {}
    
    def _save_profiles(self) -> None:
        try:
            data = {}
            for email, profile in self.profiles.items():
                profile_dict = profile.dict()
                profile_dict['first_seen'] = profile.first_seen.isoformat()
                profile_dict['last_seen'] = profile.last_seen.isoformat()
                profile_dict['common_categories'] = [cat.value for cat in profile.common_categories]
                data[email] = profile_dict
            
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info("sender_profiles_saved", count=len(self.profiles))
        except Exception as e:
            logger.error("save_profiles_failed", error=str(e))
    
    def get_profile(self, sender_email: str) -> Optional[SenderProfile]:
        return self.profiles.get(sender_email)
    
    def create_profile(self, email: Email) -> SenderProfile:
        profile = SenderProfile(
            sender_email=email.sender_email,
            sender_domain=extract_email_domain(email.sender_email),
            sender_name=email.sender_name,
            first_seen=email.date,
            last_seen=email.date,
            total_emails=1,
            emails_read=1 if email.is_read else 0,
            emails_unread=0 if email.is_read else 1,
            emails_starred=1 if email.is_starred else 0,
            unsubscribe_available=(
                email.unsubscribe_info is not None and 
                email.unsubscribe_info.method.value != "none"
            )
        )
        
        self.profiles[email.sender_email] = profile
        self._save_profiles()
        
        logger.info("sender_profile_created", sender=email.sender_email)
        return profile
    
    def update_profile(self, email: Email, category: Optional[EmailCategory] = None) -> SenderProfile:
        profile = self.profiles.get(email.sender_email)
        
        if not profile:
            profile = self.create_profile(email)
        else:
            profile.total_emails += 1
            profile.last_seen = email.date
            
            if email.is_read:
                profile.emails_read += 1
            else:
                profile.emails_unread += 1
            
            if email.is_starred:
                profile.emails_starred += 1
            
            if email.unsubscribe_info and email.unsubscribe_info.method.value != "none":
                profile.unsubscribe_available = True
            
            if category and category not in profile.common_categories:
                profile.common_categories.append(category)
                if len(profile.common_categories) > 5:
                    profile.common_categories = profile.common_categories[-5:]
            
            days_since_first = (profile.last_seen - profile.first_seen).days
            if days_since_first > 0:
                profile.pattern.frequency_per_week = (profile.total_emails / days_since_first) * 7
            
            send_hour = email.date.hour
            if send_hour not in profile.pattern.typical_send_times:
                profile.pattern.typical_send_times.append(send_hour)
                if len(profile.pattern.typical_send_times) > 10:
                    profile.pattern.typical_send_times = profile.pattern.typical_send_times[-10:]
            
            self.profiles[email.sender_email] = profile
            self._save_profiles()
        
        logger.info("sender_profile_updated", sender=email.sender_email, total_emails=profile.total_emails)
        return profile
    
    def get_all_profiles(self) -> List[SenderProfile]:
        return list(self.profiles.values())
    
    def get_profiles_by_domain(self, domain: str) -> List[SenderProfile]:
        return [p for p in self.profiles.values() if p.sender_domain == domain]
    
    def get_high_frequency_senders(self, threshold: float = 5.0) -> List[SenderProfile]:
        return [
            p for p in self.profiles.values()
            if p.pattern.frequency_per_week >= threshold
        ]
    
    def get_low_engagement_senders(self, threshold: float = 0.2) -> List[SenderProfile]:
        return [
            p for p in self.profiles.values()
            if p.engagement_score < threshold and p.total_emails >= 3
        ]

