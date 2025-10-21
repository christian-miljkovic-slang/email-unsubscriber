import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch
from src.memory.vector_store import VectorStore


class TestVectorStore:
    @pytest.fixture
    def temp_chroma_path(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def vector_store(self, temp_chroma_path):
        with patch('src.memory.vector_store.settings') as mock_settings:
            mock_settings.app.chroma_db_path = temp_chroma_path
            store = VectorStore(collection_name="test_collection")
            yield store
    
    def test_vector_store_initialization(self, vector_store):
        assert vector_store.collection_name == "test_collection"
        assert vector_store.collection is not None
    
    def test_add_document(self, vector_store):
        doc_id = vector_store.add_document(
            text="This is a test document",
            metadata={"category": "test", "type": "unit_test"}
        )
        assert doc_id is not None
        assert vector_store.count() == 1
    
    def test_query_documents(self, vector_store):
        vector_store.add_document(
            text="Machine learning is fascinating",
            metadata={"topic": "AI", "relevance": "high"}
        )
        vector_store.add_document(
            text="Python programming is fun",
            metadata={"topic": "coding", "relevance": "high"}
        )
        
        results = vector_store.query("artificial intelligence", n_results=2)
        assert len(results["ids"][0]) > 0
    
    def test_get_document(self, vector_store):
        doc_id = vector_store.add_document(
            text="Test document",
            metadata={"key": "value", "test": "true"}
        )
        
        doc = vector_store.get_document(doc_id)
        assert doc is not None
        assert doc["id"] == doc_id
        assert doc["metadata"]["key"] == "value"
    
    def test_update_document(self, vector_store):
        doc_id = vector_store.add_document(
            text="Original text",
            metadata={"version": "1", "status": "draft"}
        )
        
        success = vector_store.update_document(
            doc_id,
            metadata={"version": "2", "status": "published"}
        )
        assert success is True
    
    def test_delete_document(self, vector_store):
        doc_id = vector_store.add_document(
            text="To be deleted",
            metadata={"temp": "true", "delete_me": "yes"}
        )
        
        assert vector_store.count() == 1
        success = vector_store.delete_document(doc_id)
        assert success is True
        assert vector_store.count() == 0
