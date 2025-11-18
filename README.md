# DocAI - Multi-Document RAG Chatbot

A production-ready Retrieval-Augmented Generation (RAG) chatbot system with conversation memory and hallucination prevention.

## Features

- ✅ Multi-document PDF processing
- ✅ Semantic search using embeddings (Qwen3-Embedding-0.6B)
- ✅ Conversational AI with memory (Qwen2.5-7B)
- ✅ Hallucination prevention with strict context grounding
- ✅ Question rewriting for follow-up queries
- ✅ Source citation with relevance scores
- ✅ Persistent vector storage (ChromaDB)
- ✅ 8-bit quantization for memory efficiency

## Project Structure

```
docAI/
├── app.py              # Main application entry point
├── config.py           # Configuration settings
├── pdf_loader.py       # PDF loading and processing
├── embeddings.py       # Embedding generation
├── vector_store.py     # ChromaDB vector store management
├── llm_model.py        # LLM loading and generation
├── rag_chatbot.py      # Main RAG logic
├── requirements.txt    # Python dependencies
├── docai.ipynb        # Original notebook (for reference)
├── dataset/           # Place your PDF files here
└── chroma_db/         # Vector database (auto-created)
```

## Installation

### 1. Install Python Dependencies

```powershell
pip install -r requirements.txt
```

**Note**: If you have a CUDA-capable GPU, make sure to install the GPU version of PyTorch:

```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 2. Add Your PDF Documents

Place your PDF files in the `dataset/` directory:

```powershell
# Create dataset directory (if not exists)
New-Item -ItemType Directory -Force -Path dataset

# Copy your PDFs
Copy-Item "C:\path\to\your\pdfs\*.pdf" dataset\
```

## Usage

### Basic Usage

Run the chatbot with default settings:

```powershell
python app.py
```

This will:
1. Load all PDFs from `dataset/` directory
2. Generate embeddings and store in ChromaDB
3. Load the LLM model
4. Start an interactive chat session

### Advanced Usage

**Specify a custom PDF directory:**
```powershell
python app.py --pdf-dir "C:\path\to\pdfs"
```

**Reset the vector database:**
```powershell
python app.py --reset-db
```

**Setup only (no chat):**
```powershell
python app.py --no-chat
```

### Interactive Commands

While chatting:
- Type your question and press Enter
- `clear` - Reset conversation history
- `quit` or `exit` - Exit the application

## Example Session

```
🧑 You: What are the main topics covered in these documents?

⏳ [Processing...]

🤖 Assistant: Based on the provided documents, the main topics include...

📚 Sources:
1. 🟢 document1.pdf (Page 3) - Relevance: 0.456
   Preview: The document discusses various aspects of...

💬 [Chat history: 1 turn(s)]
```

## Configuration

Edit `config.py` to customize:

```python
# Model configurations
EMBEDDING_MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
LLM_MODEL_NAME = "Qwen/Qwen2.5-7B"

# Text chunking
CHUNK_SIZE = 512
CHUNK_OVERLAP = 100

# RAG parameters
DEFAULT_N_RESULTS = 6
SIMILARITY_THRESHOLD = 0.15
MAX_NEW_TOKENS = 512
```

## System Requirements

### Minimum Requirements
- Python 3.8+
- 16GB RAM (for CPU mode)
- 10GB free disk space

### Recommended Requirements
- Python 3.10+
- NVIDIA GPU with 8GB+ VRAM
- 32GB RAM
- 20GB free disk space

## GPU vs CPU

- **GPU (CUDA)**: Recommended for fast inference. The model uses 8-bit quantization (~8GB VRAM)
- **CPU**: Works but significantly slower. Model will use more RAM (~16GB)

The system automatically detects your hardware and configures accordingly.

## Troubleshooting

### "No PDF files found"
- Ensure PDF files are in the `dataset/` directory
- Check file permissions

### "Out of memory" errors
- Reduce `CHUNK_SIZE` in `config.py`
- Reduce `DEFAULT_N_RESULTS` in `config.py`
- Use a smaller model or CPU mode

### Import errors
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version: `python --version`

## Notes

- First run will download models (~7GB) from HuggingFace
- Models are cached in `~/.cache/huggingface/`
- Vector database is persistent and doesn't need rebuilding unless PDFs change
- Use `--reset-db` flag to rebuild the vector database

## License

This project is provided as-is for educational and research purposes.
