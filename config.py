"""
Configuration file for DocAI RAG System
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"
CHROMA_DB_PATH = BASE_DIR / "chroma_db"

# Model configurations
EMBEDDING_MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
LLM_MODEL_NAME = "Qwen/Qwen2.5-7B"

# Text processing parameters
CHUNK_SIZE = 512
CHUNK_OVERLAP = 100
TEXT_SEPARATORS = ["\n\n", "\n", " ", ""]

# Embedding parameters
EMBEDDING_BATCH_SIZE = 16
NORMALIZE_EMBEDDINGS = True

# RAG parameters
DEFAULT_N_RESULTS = 6
SIMILARITY_THRESHOLD = 0.15
MAX_NEW_TOKENS = 512
TEMPERATURE = 0.1
TOP_P = 0.85
REPETITION_PENALTY = 1.1

# Memory parameters
MAX_CHAT_HISTORY_PAIRS = 6  # Number of Q&A pairs to keep in context
MAX_MEMORY_TOKEN_LIMIT = 2000

# ChromaDB collection name
COLLECTION_NAME = "multi_doc_rag"

# OpenKM Integration settings
OPENKM_ENABLED = False  # Set to True to enable OpenKM integration
OPENKM_METADATA_FILE = DATASET_DIR / ".openkm_metadata.json"

# Device configuration (will be set at runtime)
DEVICE = None

def get_device():
    """Get the appropriate device (cuda/cpu)"""
    import torch
    global DEVICE
    if DEVICE is None:
        DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
    return DEVICE

def ensure_directories():
    """Ensure all required directories exist"""
    DATASET_DIR.mkdir(exist_ok=True)
    CHROMA_DB_PATH.mkdir(exist_ok=True)
