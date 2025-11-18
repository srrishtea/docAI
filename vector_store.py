"""
Vector Store Management Module using ChromaDB
"""
import chromadb
from pathlib import Path
from typing import List, Dict, Any
import numpy as np
from langchain.schema import Document

import config


class VectorStore:
    """Manages ChromaDB vector store for document embeddings"""
    
    def __init__(self, db_path: Path = None, collection_name: str = None):
        """
        Initialize ChromaDB vector store.
        
        Args:
            db_path: Path to ChromaDB persistence directory
            collection_name: Name of the collection
        """
        self.db_path = db_path or config.CHROMA_DB_PATH
        self.collection_name = collection_name or config.COLLECTION_NAME
        
        # Ensure directory exists
        self.db_path.mkdir(exist_ok=True)
        
        print(f"🗄️  Initializing ChromaDB at: {self.db_path}")
        
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.collection = None
    
    def create_collection(self, reset: bool = False) -> chromadb.Collection:
        """
        Create or get a collection.
        
        Args:
            reset: If True, delete existing collection and create new one
            
        Returns:
            ChromaDB collection object
        """
        if reset:
            try:
                self.client.delete_collection(name=self.collection_name)
                print(f"🗑️  Deleted existing collection: {self.collection_name}")
            except:
                pass
        
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "Multi-document RAG with source tracking"}
        )
        
        print(f"✅ Created collection: {self.collection_name}")
        
        return self.collection
    
    def get_collection(self) -> chromadb.Collection:
        """
        Get existing collection.
        
        Returns:
            ChromaDB collection object
        """
        if self.collection is None:
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                print(f"✅ Retrieved existing collection: {self.collection_name}")
            except:
                raise ValueError(f"Collection '{self.collection_name}' not found. Create it first.")
        
        return self.collection
    
    def add_documents(
        self,
        embeddings: np.ndarray,
        text_chunks: List[Document],
        chunk_texts: List[str]
    ) -> int:
        """
        Add documents to the vector store.
        
        Args:
            embeddings: Numpy array of embeddings
            text_chunks: List of LangChain Document chunks
            chunk_texts: List of text strings
            
        Returns:
            Number of documents added
        """
        if self.collection is None:
            raise ValueError("Collection not initialized. Call create_collection() or get_collection() first.")
        
        print(f"\n💾 Adding {len(text_chunks)} chunks to vector store...")
        
        # Prepare metadata
        metadatas = []
        for chunk in text_chunks:
            # Handle both Windows and Unix path separators
            source = chunk.metadata.get("source", "Unknown")
            if isinstance(source, str):
                source = source.replace('\\', '/').split('/')[-1]
            
            metadatas.append({
                "page_number": chunk.metadata.get("page_number", 0),  
                "source": source,     
                "page": chunk.metadata.get("page", 0)
            })
        
        # Add to collection
        self.collection.add(
            embeddings=embeddings.tolist(),
            documents=chunk_texts,
            metadatas=metadatas,
            ids=[f"chunk_{i}" for i in range(len(text_chunks))]
        )
        
        count = self.collection.count()
        print(f"✅ Added {count} chunks to vector store")
        
        return count
    
    def query(
        self,
        query_embedding: np.ndarray,
        n_results: int = None,
        include: List[str] = None
    ) -> Dict[str, Any]:
        """
        Query the vector store.
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            include: List of fields to include in results
            
        Returns:
            Dictionary with query results
        """
        if self.collection is None:
            self.get_collection()
        
        n_results = n_results or config.DEFAULT_N_RESULTS
        include = include or ['documents', 'metadatas', 'distances']
        
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=n_results,
            include=include
        )
        
        return results
    
    def get_collection_count(self) -> int:
        """Get the number of documents in the collection"""
        if self.collection is None:
            self.get_collection()
        return self.collection.count()
    
    def delete_collection(self):
        """Delete the collection"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = None
            print(f"🗑️  Deleted collection: {self.collection_name}")
        except Exception as e:
            print(f"⚠️  Error deleting collection: {e}")
