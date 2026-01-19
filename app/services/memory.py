import chromadb
from chromadb.utils import embedding_functions
import os

class MemoryService:
    def __init__(self, persist_directory="data/memory"):
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name="agi_memory",
            metadata={"hnsw:space": "cosine"}
        )
        # Using default embedding function (sentence-transformers)
        self.ef = embedding_functions.DefaultEmbeddingFunction()

    async def store_memory(self, user_id, text, metadata={}):
        self.collection.add(
            documents=[text],
            metadatas=[{"user": user_id, **metadata}],
            ids=[f"{user_id}_{os.urandom(4).hex()}"]
        )

    async def retrieve_memories(self, user_id, query, n_results=5):
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"user": user_id}
        )
        return results["documents"][0]

memory_service = MemoryService()
