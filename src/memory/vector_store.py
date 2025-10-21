import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
import uuid

from src.utils.config import settings
from src.utils.logging import get_logger


logger = get_logger(__name__)


class VectorStore:
    def __init__(self, collection_name: str = "preferences"):
        self.client = chromadb.PersistentClient(
            path=settings.app.chroma_db_path,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "User email preferences and decisions"}
        )
        logger.info("vector_store_initialized", collection=collection_name)
    
    def add_document(
        self,
        text: str,
        metadata: Dict[str, Any],
        document_id: Optional[str] = None
    ) -> str:
        if document_id is None:
            document_id = str(uuid.uuid4())
        
        try:
            self.collection.add(
                documents=[text],
                metadatas=[metadata],
                ids=[document_id]
            )
            logger.info("document_added", document_id=document_id)
            return document_id
        except Exception as e:
            logger.error("add_document_failed", error=str(e))
            raise
    
    def query(
        self,
        query_text: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results,
                where=where
            )
            logger.info("query_executed", n_results=len(results["ids"][0]) if results["ids"] else 0)
            return results
        except Exception as e:
            logger.error("query_failed", error=str(e))
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}
    
    def update_document(
        self,
        document_id: str,
        text: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        try:
            update_kwargs = {"ids": [document_id]}
            if text:
                update_kwargs["documents"] = [text]
            if metadata:
                update_kwargs["metadatas"] = [metadata]
            
            self.collection.update(**update_kwargs)
            logger.info("document_updated", document_id=document_id)
            return True
        except Exception as e:
            logger.error("update_document_failed", document_id=document_id, error=str(e))
            return False
    
    def delete_document(self, document_id: str) -> bool:
        try:
            self.collection.delete(ids=[document_id])
            logger.info("document_deleted", document_id=document_id)
            return True
        except Exception as e:
            logger.error("delete_document_failed", document_id=document_id, error=str(e))
            return False
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        try:
            result = self.collection.get(ids=[document_id])
            if result["ids"]:
                return {
                    "id": result["ids"][0],
                    "document": result["documents"][0] if result["documents"] else None,
                    "metadata": result["metadatas"][0] if result["metadatas"] else None
                }
            return None
        except Exception as e:
            logger.error("get_document_failed", document_id=document_id, error=str(e))
            return None
    
    def count(self) -> int:
        try:
            return self.collection.count()
        except Exception as e:
            logger.error("count_failed", error=str(e))
            return 0
    
    def reset(self) -> None:
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(name=self.collection_name)
            logger.info("collection_reset", collection=self.collection_name)
        except Exception as e:
            logger.error("reset_failed", error=str(e))

