"""
Embedding Generation Module
"""
import numpy as np
from typing import List
from sentence_transformers import SentenceTransformer
from langchain.schema import Document

import config


class EmbeddingGenerator:
    """Handles generation of embeddings using SentenceTransformer models"""
    
    def __init__(self, model_name: str = None, device: str = None):
        """
        Initialize the embedding model.
        
        Args:
            model_name: Name of the SentenceTransformer model
            device: Device to use ('cuda' or 'cpu')
        """
        self.model_name = model_name or config.EMBEDDING_MODEL_NAME
        self.device = device or config.get_device()
        
        print(f"🔧 Loading embedding model: {self.model_name}")
        print(f"🖥️  Using device: {self.device}")
        
        self.model = SentenceTransformer(
            self.model_name,
            device=self.device,
            trust_remote_code=True
        )
        
        embedding_dim = self.model.get_sentence_embedding_dimension()
        print(f"✅ Embedding model loaded! Dimension: {embedding_dim}")
    
    def generate_embeddings(
        self, 
        texts: List[str], 
        batch_size: int = None,
        show_progress: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            batch_size: Batch size for encoding
            show_progress: Whether to show progress bar
            
        Returns:
            Numpy array of embeddings
        """
        batch_size = batch_size or config.EMBEDDING_BATCH_SIZE
        
        print(f"\n🔄 Generating embeddings for {len(texts)} texts...")
        
        embeddings = self.model.encode(
            texts,
            show_progress_bar=show_progress,
            batch_size=batch_size,
            normalize_embeddings=config.NORMALIZE_EMBEDDINGS, 
            convert_to_numpy=True
        )
        
        print(f"✅ Embeddings generated! Shape: {embeddings.shape}")
        
        return embeddings
    
    def generate_embeddings_from_chunks(
        self, 
        text_chunks: List[Document],
        batch_size: int = None,
        show_progress: bool = True
    ) -> tuple[np.ndarray, List[str]]:
        """
        Generate embeddings from LangChain Document chunks.
        
        Args:
            text_chunks: List of LangChain Document objects
            batch_size: Batch size for encoding
            show_progress: Whether to show progress bar
            
        Returns:
            Tuple of (embeddings_array, list_of_texts)
        """
        chunk_texts = [chunk.page_content for chunk in text_chunks]
        embeddings = self.generate_embeddings(chunk_texts, batch_size, show_progress)
        
        return embeddings, chunk_texts
    
    def encode_query(self, query: str) -> np.ndarray:
        """
        Encode a single query string.
        
        Args:
            query: Query text
            
        Returns:
            Numpy array of query embedding
        """
        embedding = self.model.encode(
            [query], 
            normalize_embeddings=config.NORMALIZE_EMBEDDINGS,
            convert_to_numpy=True
        )
        
        return embedding
