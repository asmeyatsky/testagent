"""
Vector Database: Stores visual embeddings for page recognition
"""
from typing import List, Dict, Any, Optional
import os
import hashlib
from ..config import SentinelConfig


class VectorDB:
    """Manages vector database for page embeddings"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
        self.collection = None
        self._initialize_db()
    
    def _initialize_db(self):
        """Initialize vector database"""
        if self.config.vectordb.provider == "chroma":
            try:
                import chromadb
                from chromadb.config import Settings
                
                # Create client
                client = chromadb.PersistentClient(
                    path=self.config.vectordb.persist_directory,
                    settings=Settings(anonymized_telemetry=False)
                )
                
                # Get or create collection
                self.collection = client.get_or_create_collection(
                    name=self.config.vectordb.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            except ImportError:
                print("ChromaDB not available, using in-memory storage")
                self.collection = None
        else:
            self.collection = None
    
    def store_page_embedding(
        self,
        url: str,
        screenshot: bytes,
        metadata: Dict[str, Any],
    ) -> str:
        """Store page embedding"""
        # Generate embedding ID
        embedding_id = self._generate_id(url, screenshot)
        
        # For now, we'll store metadata
        # In a full implementation, you'd generate actual embeddings using a vision model
        if self.collection:
            try:
                # Generate a simple embedding (placeholder)
                # In production, use a vision model like CLIP
                embedding = self._generate_embedding(screenshot)
                
                self.collection.add(
                    ids=[embedding_id],
                    embeddings=[embedding],
                    metadatas=[{
                        "url": url,
                        **metadata
                    }],
                    documents=[url]  # Store URL as document
                )
            except Exception as e:
                print(f"Error storing embedding: {e}")
        
        return embedding_id
    
    def find_similar_pages(
        self,
        screenshot: bytes,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """Find similar pages based on visual similarity"""
        if not self.collection:
            return []
        
        try:
            # Generate embedding for query
            query_embedding = self._generate_embedding(screenshot)
            
            # Search
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
            )
            
            # Format results
            similar_pages = []
            if results['ids'] and len(results['ids'][0]) > 0:
                for i, page_id in enumerate(results['ids'][0]):
                    similar_pages.append({
                        "id": page_id,
                        "url": results['metadatas'][0][i].get("url", ""),
                        "distance": results['distances'][0][i] if 'distances' in results else 0,
                        "metadata": results['metadatas'][0][i],
                    })
            
            return similar_pages
        except Exception as e:
            print(f"Error finding similar pages: {e}")
            return []
    
    def _generate_embedding(self, screenshot: bytes) -> List[float]:
        """Generate embedding from screenshot"""
        # Placeholder: In production, use a vision model
        # For now, return a simple hash-based embedding
        hash_obj = hashlib.md5(screenshot)
        hash_hex = hash_obj.hexdigest()
        
        # Convert to 384-dimensional vector (common embedding size)
        # This is a placeholder - use actual vision model in production
        embedding = [float(int(hash_hex[i:i+2], 16)) / 255.0 for i in range(0, min(384, len(hash_hex)), 2)]
        
        # Pad or truncate to 384 dimensions
        while len(embedding) < 384:
            embedding.append(0.0)
        embedding = embedding[:384]
        
        return embedding
    
    def _generate_id(self, url: str, screenshot: bytes) -> str:
        """Generate unique ID for page"""
        combined = url + hashlib.md5(screenshot).hexdigest()
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
