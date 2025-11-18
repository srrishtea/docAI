# OpenKM Integration - Quick Start Guide

## 🎯 What This Does
Connects your RAG chatbot to OpenKM document management system, allowing you to query documents stored in OpenKM.

---

## 📋 Prerequisites

1. **OpenKM Running**
   - OpenKM server accessible at `http://localhost:8080/OpenKM`
   - You have valid credentials (username/password)

2. **Python Environment**
   - Python 3.8+ installed
   - All dependencies installed

---

## 🚀 Step-by-Step Setup

### Step 1: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 2: Configure OpenKM Credentials

Create a `.env` file in the project root:

```powershell
# Copy the example file
Copy-Item .env.example .env

# Edit .env with your credentials
notepad .env
```

Edit the `.env` file:
```env
OPENKM_BASE_URL=http://localhost:8080/OpenKM
OPENKM_USERNAME=okmAdmin
OPENKM_PASSWORD=your_password_here
OPENKM_SYNC_FOLDER=/okm:root
OPENKM_FILE_TYPES=pdf,PDF
OPENKM_DOWNLOAD_DIR=dataset
```

### Step 3: Test OpenKM Connection

```powershell
python -c "from openkm_client import OpenKMClient; client = OpenKMClient(); client.test_connection()"
```

Expected output:
```
✓ Successfully connected to OpenKM
```

### Step 4: Sync Documents from OpenKM

```powershell
# Full sync - downloads all PDFs from OpenKM
python app_openkm.py --sync --no-chat
```

Or for incremental sync (only new/modified docs):
```powershell
python app_openkm.py --sync --incremental --no-chat
```

### Step 5: Run the Chatbot

```powershell
# Start chatbot with OpenKM integration
python app_openkm.py
```

If documents are already synced:
```powershell
# Just start chatbot (no sync)
python app_openkm.py --no-sync
```

---

## 💬 Usage Examples

### Example 1: First-Time Setup
```powershell
# Sync and start chatbot
python app_openkm.py --sync --chat
```

### Example 2: Daily Use (Documents Already Synced)
```powershell
# No sync, just chat
python app_openkm.py
```

### Example 3: Update Documents
```powershell
# Sync only new/modified documents
python app_openkm.py --sync --incremental --reset-db
```

### Example 4: Specific Folder
```powershell
# Sync specific OpenKM folder
python app_openkm.py --sync --openkm-folder "/okm:root/Documents/Reports"
```

### Example 5: Search OpenKM
```powershell
# Search without starting RAG
python app_openkm.py --search-only "annual report"
```

### Example 6: Clean Cache
```powershell
# Remove all downloaded PDFs and metadata
python app_openkm.py --clean-cache
```

---

## 🎮 Interactive Commands

While chatting, you can use these commands:

| Command | Description |
|---------|-------------|
| `quit` or `exit` | Exit the application |
| `clear` | Reset conversation history |
| `sync` | Sync new documents from OpenKM |
| `search <keywords>` | Search OpenKM directly |

---

## 📊 Sample Session

```
🧑 You: What documents do we have about project management?

⏳ [Processing...]

🤖 Assistant: Based on the provided documents, we have several documents 
about project management including methodologies, best practices, and 
case studies...

📚 Sources:
1. 🟢 ProjectManagement_Guide.pdf (Page 5) - Relevance: 0.456
   🔗 OpenKM: http://localhost:8080/OpenKM/frontend/index.jsp?uuid=abc123
   📂 Path: /okm:root/Documents/ProjectManagement_Guide.pdf
   Preview: This guide covers the fundamental principles of project...

2. 🟡 Agile_Methodology.pdf (Page 12) - Relevance: 0.234
   🔗 OpenKM: http://localhost:8080/OpenKM/frontend/index.jsp?uuid=def456
   📂 Path: /okm:root/Documents/Agile_Methodology.pdf
   Preview: Agile methodology emphasizes iterative development...

💬 [Chat history: 1 turn(s)]
```

---

## 🔧 Troubleshooting

### Problem: "Cannot connect to OpenKM"

**Solutions:**
1. Check if OpenKM is running: Open `http://localhost:8080/OpenKM` in browser
2. Verify credentials in `.env` file
3. Check network/firewall settings

### Problem: "No PDF files found"

**Solutions:**
1. Ensure OpenKM has PDF documents
2. Check `OPENKM_SYNC_FOLDER` path in `.env`
3. Run sync with `--sync` flag first

### Problem: "Import errors"

**Solutions:**
```powershell
pip install --upgrade -r requirements.txt
pip install python-dotenv requests
```

### Problem: "Out of memory"

**Solutions:**
1. Sync fewer documents (use specific folder)
2. Reduce chunk size in `config.py`
3. Use CPU mode if GPU memory is limited

---

## 📁 File Structure After Setup

```
docAI/
├── .env                    # Your OpenKM credentials (DO NOT COMMIT!)
├── dataset/
│   ├── document1.pdf      # Downloaded from OpenKM
│   ├── document2.pdf      # Downloaded from OpenKM
│   └── .openkm_metadata.json  # OpenKM sync metadata
├── chroma_db/             # Vector database
│   └── ...
└── [Python files]
```

---

## 🔐 Security Notes

1. **Never commit `.env` file to git** - Contains sensitive credentials
2. The `.gitignore` file is configured to ignore `.env`
3. Use environment-specific credentials
4. For production, use proper secret management

---

## 🎓 Workflow Overview

```
┌─────────────────────────────────────────────────┐
│  1. Documents in OpenKM                         │
│     http://localhost:8080/OpenKM                │
└──────────────────┬──────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────┐
│  2. Sync Documents (app_openkm.py --sync)       │
│     Downloads PDFs to dataset/ folder           │
│     Tracks metadata in .openkm_metadata.json    │
└──────────────────┬──────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────┐
│  3. Process & Embed (automatic)                 │
│     Extracts text → Generates embeddings        │
│     Stores in ChromaDB with OpenKM metadata     │
└──────────────────┬──────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────┐
│  4. Query & Get Answers                         │
│     Ask questions → Get answers with sources    │
│     Click OpenKM links to view original docs    │
└─────────────────────────────────────────────────┘
```

---

## 📞 Support

If you encounter issues:
1. Check the roadmap: `OPENKM_INTEGRATION_ROADMAP.md`
2. Review error messages carefully
3. Check OpenKM logs
4. Verify network connectivity

---

## ✅ Next Steps

Once setup is complete:
1. ✅ Test with simple queries
2. ✅ Verify source citations work
3. ✅ Check OpenKM links open correctly
4. ✅ Set up incremental sync schedule
5. ✅ Consider web interface (future)

---

## 🎉 You're Ready!

Your RAG chatbot is now connected to OpenKM. Documents will be automatically synced and indexed for intelligent querying.

Happy querying! 🚀
