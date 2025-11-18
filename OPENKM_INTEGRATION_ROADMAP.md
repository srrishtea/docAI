# OpenKM Integration Roadmap for DocAI RAG System

## 🎯 Goal
Integrate OpenKM document management system with the RAG chatbot to query documents stored in OpenKM instead of local PDFs.

---

## 📋 Integration Architecture

```
┌─────────────────┐
│   OpenKM DMS    │ (Document Storage)
│  localhost:8080 │
└────────┬────────┘
         │ REST API
         ▼
┌─────────────────┐
│ OpenKM Client   │ (Download & Sync)
│ openkm_client.py│
└────────┬────────┘
         │ PDF Files
         ▼
┌─────────────────┐
│  PDF Loader     │ (Text Extraction)
│ pdf_loader.py   │
└────────┬────────┘
         │ Text Chunks
         ▼
┌─────────────────┐
│  Embeddings     │ (Vector Generation)
│ embeddings.py   │
└────────┬────────┘
         │ Vectors
         ▼
┌─────────────────┐
│ Vector Store    │ (ChromaDB)
│ vector_store.py │
└────────┬────────┘
         │ Context
         ▼
┌─────────────────┐
│  RAG Chatbot    │ (Q&A Interface)
│ rag_chatbot.py  │
└─────────────────┘
```

---

## 🚀 Implementation Steps

### Phase 1: Setup & Configuration ✅ (You already have this)
- [x] OpenKM REST API client (`openkm_client.py`)
- [x] Environment configuration
- [ ] Create `.env` file with credentials

### Phase 2: Document Synchronization (NEW)
- [ ] Sync documents from OpenKM to local storage
- [ ] Track metadata (UUID, path, modified date)
- [ ] Handle incremental updates
- [ ] Support PDF filtering

### Phase 3: Integration with RAG Pipeline (NEW)
- [ ] Modify PDF loader to work with OpenKM downloads
- [ ] Store OpenKM metadata in vector database
- [ ] Enable source linking back to OpenKM

### Phase 4: Advanced Features (FUTURE)
- [ ] Real-time sync with OpenKM
- [ ] Selective folder processing
- [ ] Document versioning support
- [ ] Search OpenKM before downloading

---

## 📦 Required Files

### 1. `.env` file (Credentials)
```env
OPENKM_BASE_URL=http://localhost:8080/OpenKM
OPENKM_USERNAME=okmAdmin
OPENKM_PASSWORD=admin
```

### 2. `openkm_sync.py` (NEW) - Synchronization module
- Downloads documents from OpenKM
- Tracks changes and updates
- Manages local cache

### 3. `app_openkm.py` (NEW) - OpenKM-enabled application
- Combines OpenKM sync with RAG pipeline
- Provides unified interface

### 4. Update `config.py` - Add OpenKM settings

---

## 🔧 Implementation Details

### Step 1: Create .env file
Store OpenKM credentials securely

### Step 2: Create openkm_sync.py
Handles document synchronization logic

### Step 3: Create app_openkm.py
Main application with OpenKM integration

### Step 4: Update existing modules
Enhance to support OpenKM metadata

---

## 🎓 Usage Workflow

### Option A: One-time Sync
```powershell
# Sync all documents from OpenKM
python app_openkm.py --sync

# Then run chatbot normally
python app.py
```

### Option B: Sync + Chat
```powershell
# Sync and start chatbot in one command
python app_openkm.py --sync --chat
```

### Option C: Update existing database
```powershell
# Only download new/modified documents
python app_openkm.py --sync --incremental
```

---

## 🛡️ Benefits of This Approach

1. **Centralized Storage**: Documents remain in OpenKM
2. **Local Caching**: Fast access to downloaded PDFs
3. **Metadata Tracking**: Link answers back to OpenKM documents
4. **Incremental Updates**: Only sync changed documents
5. **Existing Code Reuse**: Minimal changes to current RAG system

---

## 📊 Metadata Enhancement

When documents come from OpenKM, we'll track:
- **UUID**: OpenKM document identifier
- **Path**: Document location in OpenKM
- **Version**: Document version info
- **Modified Date**: Last modification timestamp
- **Author**: Document creator
- **OpenKM URL**: Direct link to document

---

## 🔄 Update Strategy

### Initial Load
1. Download all PDFs from OpenKM
2. Process and embed documents
3. Store in ChromaDB with OpenKM metadata

### Incremental Updates
1. Check for new/modified documents in OpenKM
2. Download only changed documents
3. Update vector database
4. Maintain conversation history

---

## ⚠️ Important Considerations

1. **Network**: OpenKM must be accessible at `localhost:8080`
2. **Credentials**: Store in `.env` file (never commit!)
3. **Storage**: Ensure enough disk space for PDFs
4. **Performance**: Large document sets may take time
5. **Permissions**: User must have read access in OpenKM

---

## 🎯 Next Steps

Ready to implement? I'll create:
1. `.env.example` file (template for credentials)
2. `openkm_sync.py` (synchronization module)
3. `app_openkm.py` (OpenKM-enabled application)
4. Update `config.py` with OpenKM settings
5. Create usage examples

Let me know if you want me to proceed! 🚀
