from typing import List, Dict, Any, Optional
import uuid
import json
from datetime import datetime

from src.memory.vector_store import VectorStore
from src.schemas.decision import UserPreference, UserFeedback, DecisionType
from src.utils.logging import get_logger


logger = get_logger(__name__)


class PreferenceRepository:
    def __init__(self):
        self.vector_store = VectorStore(collection_name="preferences")
        self.feedback_store = VectorStore(collection_name="feedback")
        logger.info("preference_repository_initialized")
    
    def add_preference(
        self,
        description: str,
        topics: List[str],
        keywords: List[str],
        preference_type: str,
        sender_patterns: Optional[List[str]] = None,
        strength: float = 1.0
    ) -> UserPreference:
        preference_id = str(uuid.uuid4())
        
        preference = UserPreference(
            preference_id=preference_id,
            description=description,
            topics=topics,
            keywords=keywords,
            sender_patterns=sender_patterns or [],
            preference_type=preference_type,
            strength=strength
        )
        
        embedding_text = f"{description}. Topics: {', '.join(topics)}. Keywords: {', '.join(keywords)}"
        
        self.vector_store.add_document(
            text=embedding_text,
            metadata={
                "preference_id": preference_id,
                "preference_type": preference_type,
                "strength": strength,
                "topics": json.dumps(topics),
                "keywords": json.dumps(keywords),
                "created_at": preference.created_at.isoformat()
            },
            document_id=preference_id
        )
        
        logger.info("preference_added", preference_id=preference_id, type=preference_type)
        return preference
    
    def find_similar_preferences(
        self,
        query: str,
        preference_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        where_filter = None
        if preference_type:
            where_filter = {"preference_type": preference_type}
        
        results = self.vector_store.query(
            query_text=query,
            n_results=top_k,
            where=where_filter
        )
        
        similar_prefs = []
        if results["ids"] and results["ids"][0]:
            for i, pref_id in enumerate(results["ids"][0]):
                similar_prefs.append({
                    "preference_id": pref_id,
                    "metadata": results["metadatas"][0][i],
                    "similarity": 1 - results["distances"][0][i] if results["distances"] else 0.0,
                    "content": results["documents"][0][i] if results["documents"] else ""
                })
        
        return similar_prefs
    
    def add_feedback(
        self,
        email_id: str,
        sender_email: str,
        original_decision: DecisionType,
        is_correct: bool,
        user_correction: Optional[DecisionType] = None,
        feedback_text: Optional[str] = None,
        email_features: Optional[Dict[str, Any]] = None
    ) -> UserFeedback:
        feedback_id = str(uuid.uuid4())
        
        feedback = UserFeedback(
            feedback_id=feedback_id,
            email_id=email_id,
            sender_email=sender_email,
            original_decision=original_decision,
            user_correction=user_correction,
            is_correct=is_correct,
            feedback_text=feedback_text
        )
        
        embedding_text = f"Email from {sender_email}. "
        embedding_text += f"Original decision: {original_decision}. "
        embedding_text += f"User {'agreed' if is_correct else 'disagreed'}. "
        if user_correction:
            embedding_text += f"Correction: {user_correction}. "
        if feedback_text:
            embedding_text += f"Feedback: {feedback_text}"
        
        metadata = {
            "feedback_id": feedback_id,
            "email_id": email_id,
            "sender_email": sender_email,
            "original_decision": original_decision.value,
            "is_correct": is_correct,
            "timestamp": feedback.timestamp.isoformat()
        }
        
        if user_correction:
            metadata["user_correction"] = user_correction.value
        
        if email_features:
            for key, value in email_features.items():
                if isinstance(value, list):
                    metadata[key] = json.dumps(value)
                else:
                    metadata[key] = value
        
        self.feedback_store.add_document(
            text=embedding_text,
            metadata=metadata,
            document_id=feedback_id
        )
        
        logger.info(
            "feedback_added",
            feedback_id=feedback_id,
            is_correct=is_correct,
            sender=sender_email
        )
        return feedback
    
    def find_similar_decisions(
        self,
        email_context: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        results = self.feedback_store.query(
            query_text=email_context,
            n_results=top_k
        )
        
        similar_decisions = []
        if results["ids"] and results["ids"][0]:
            for i, feedback_id in enumerate(results["ids"][0]):
                similar_decisions.append({
                    "feedback_id": feedback_id,
                    "metadata": results["metadatas"][0][i],
                    "similarity": 1 - results["distances"][0][i] if results["distances"] else 0.0,
                    "content": results["documents"][0][i] if results["documents"] else ""
                })
        
        return similar_decisions
    
    def learn_from_feedback(self, feedback: UserFeedback, email_features: Dict[str, Any]) -> None:
        if not feedback.is_correct and feedback.user_correction:
            if feedback.user_correction == DecisionType.UNSUBSCRIBE:
                topics = email_features.get("topics", [])
                keywords = email_features.get("keywords", [])
                
                if topics or keywords:
                    self.add_preference(
                        description=f"User prefers to unsubscribe from emails like this",
                        topics=topics,
                        keywords=keywords,
                        preference_type="unsubscribe",
                        sender_patterns=[email_features.get("sender_domain", "")],
                        strength=0.8
                    )
            
            elif feedback.user_correction == DecisionType.KEEP:
                topics = email_features.get("topics", [])
                keywords = email_features.get("keywords", [])
                
                if topics or keywords:
                    self.add_preference(
                        description=f"User prefers to keep emails like this",
                        topics=topics,
                        keywords=keywords,
                        preference_type="keep",
                        sender_patterns=[email_features.get("sender_domain", "")],
                        strength=0.8
                    )
        
        logger.info("learned_from_feedback", feedback_id=feedback.feedback_id)
    
    def get_preference_count(self) -> int:
        return self.vector_store.count()
    
    def get_feedback_count(self) -> int:
        return self.feedback_store.count()

