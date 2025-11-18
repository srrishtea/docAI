"""
OpenKM-Enabled Application - Main entry point with OpenKM integration
"""
import argparse
from pathlib import Path

import config
from openkm_sync import OpenKMSync
from pdf_loader import process_pdfs
from embeddings import EmbeddingGenerator
from vector_store import VectorStore
from llm_model import LLMModel
from rag_chatbot import RAGChatbot


def sync_from_openkm(incremental: bool = False, folder: str = None) -> bool:
    """
    Sync documents from OpenKM to local storage.
    
    Args:
        incremental: If True, only download new/modified documents
        folder: OpenKM folder to sync from
        
    Returns:
        True if sync was successful
    """
    try:
        sync = OpenKMSync(sync_folder=folder)
        downloaded = sync.sync_documents(incremental=incremental)
        return len(downloaded) > 0 or incremental
    except Exception as e:
        print(f"❌ Sync failed: {e}")
        return False


def setup_rag_with_openkm(
    sync_first: bool = True,
    incremental: bool = False,
    openkm_folder: str = None,
    reset_db: bool = False
) -> tuple[RAGChatbot, OpenKMSync]:
    """
    Complete setup of RAG system with OpenKM integration.
    
    Args:
        sync_first: Whether to sync from OpenKM before setup
        incremental: Only download new/modified documents
        openkm_folder: OpenKM folder to sync from
        reset_db: Whether to reset the vector database
        
    Returns:
        Tuple of (RAGChatbot, OpenKMSync)
    """
    print("=" * 80)
    print("🚀 DocAI RAG System with OpenKM Integration")
    print("=" * 80)
    
    # Ensure directories exist
    config.ensure_directories()
    
    # Initialize OpenKM sync
    openkm_sync = OpenKMSync(sync_folder=openkm_folder)
    
    # Sync documents from OpenKM if requested
    if sync_first:
        print("\n📥 Step 0: Syncing documents from OpenKM...")
        downloaded = openkm_sync.sync_documents(incremental=incremental)
        
        if not downloaded and not incremental:
            print("⚠️  No documents downloaded. Checking if local PDFs exist...")
            pdf_files = list(config.DATASET_DIR.glob("*.pdf"))
            if not pdf_files:
                print("❌ No PDF files found. Cannot proceed.")
                return None, None
    
    # Step 1: Load and process PDFs
    print("\n📚 Step 1: Loading and processing PDFs...")
    documents, text_chunks, df = process_pdfs()
    
    # Step 2: Initialize embedding model
    print("\n🔤 Step 2: Loading embedding model...")
    embedding_generator = EmbeddingGenerator()
    
    # Step 3: Generate embeddings
    print("\n🧮 Step 3: Generating embeddings...")
    embeddings, chunk_texts = embedding_generator.generate_embeddings_from_chunks(text_chunks)
    
    # Step 4: Setup vector store
    print("\n🗄️  Step 4: Setting up vector store...")
    vector_store = VectorStore()
    vector_store.create_collection(reset=reset_db)
    vector_store.add_documents(embeddings, text_chunks, chunk_texts)
    
    # Step 5: Load LLM
    print("\n🤖 Step 5: Loading LLM model...")
    llm_model = LLMModel()
    
    # Step 6: Initialize RAG chatbot
    print("\n💬 Step 6: Initializing RAG chatbot...")
    chatbot = RAGChatbot(
        embedding_generator=embedding_generator,
        vector_store=vector_store,
        llm_model=llm_model
    )
    
    print("\n" + "=" * 80)
    print("✅ RAG System Setup Complete with OpenKM Integration!")
    print("=" * 80)
    
    return chatbot, openkm_sync


def run_interactive_chat_with_openkm(chatbot: RAGChatbot, openkm_sync: OpenKMSync):
    """
    Run interactive chat session with OpenKM source links.
    
    Args:
        chatbot: Initialized RAGChatbot instance
        openkm_sync: OpenKMSync instance for metadata lookup
    """
    print("\n🤖 Advanced Multi-turn RAG Chatbot with OpenKM Integration")
    print("Commands:")
    print("  - Type your question to chat")
    print("  - 'quit' or 'exit' to exit")
    print("  - 'clear' to reset conversation history")
    print("  - 'sync' to sync new documents from OpenKM")
    print("  - 'search <keywords>' to search OpenKM directly")
    print("=" * 80)
    
    while True:
        try:
            user_input = input("\n🧑 You: ").strip()
            
            # Handle exit commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            # Handle clear command
            if user_input.lower() == 'clear':
                chatbot.clear_memory()
                continue
            
            # Handle sync command
            if user_input.lower() == 'sync':
                print("\n🔄 Syncing documents from OpenKM...")
                openkm_sync.sync_documents(incremental=True)
                print("⚠️  Note: Restart the application to process new documents")
                continue
            
            # Handle search command
            if user_input.lower().startswith('search '):
                keywords = user_input[7:].strip()
                openkm_sync.search_in_openkm(keywords)
                continue
            
            # Skip empty input
            if not user_input:
                continue
            
            # Process question
            print("\n⏳ [Processing...]")
            
            answer, sources = chatbot.query(user_input)
            
            print(f"\n🤖 Assistant: {answer}")
            
            # Display sources with OpenKM links
            if sources:
                print("\n📚 Sources:")
                for i, source in enumerate(sources, 1):
                    source_file = source['source']
                    quality = "🟢" if source['similarity'] > 0.3 else "🟡" if source['similarity'] > 0.15 else "🔴"
                    
                    # Get OpenKM metadata
                    openkm_meta = openkm_sync.get_document_metadata(filename=source_file)
                    
                    print(f"{i}. {quality} {source_file} (Page {source['page']}) - Relevance: {source['similarity']:.3f}")
                    
                    # Show OpenKM link if available
                    if openkm_meta:
                        openkm_url = openkm_meta.get('openkm_url', '')
                        openkm_path = openkm_meta.get('path', '')
                        if openkm_url:
                            print(f"   🔗 OpenKM: {openkm_url}")
                        if openkm_path:
                            print(f"   📂 Path: {openkm_path}")
                    
                    print(f"   Preview: {source['text_preview']}...")
            else:
                print("\n⚠️  No relevant sources found")
            
            # Display chat history length
            history_len = chatbot.get_chat_history_length()
            print(f"\n💬 [Chat history: {history_len} turn(s)]")
            print("=" * 80)
            
        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("Please try again or type 'quit' to exit.")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="DocAI RAG Chatbot with OpenKM Integration")
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Sync documents from OpenKM before starting"
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Only download new/modified documents (use with --sync)"
    )
    parser.add_argument(
        "--openkm-folder",
        type=str,
        default=None,
        help="OpenKM folder to sync from (default: /okm:root)"
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Reset the vector database"
    )
    parser.add_argument(
        "--no-chat",
        action="store_true",
        help="Setup only, don't start chat"
    )
    parser.add_argument(
        "--search-only",
        type=str,
        help="Search OpenKM and exit (no RAG setup)"
    )
    parser.add_argument(
        "--clean-cache",
        action="store_true",
        help="Clean local OpenKM cache and exit"
    )
    
    args = parser.parse_args()
    
    try:
        # Handle clean cache command
        if args.clean_cache:
            sync = OpenKMSync(sync_folder=args.openkm_folder)
            sync.clean_local_cache()
            return 0
        
        # Handle search-only command
        if args.search_only:
            sync = OpenKMSync(sync_folder=args.openkm_folder)
            sync.search_in_openkm(args.search_only)
            return 0
        
        # Setup RAG system with OpenKM
        chatbot, openkm_sync = setup_rag_with_openkm(
            sync_first=args.sync,
            incremental=args.incremental,
            openkm_folder=args.openkm_folder,
            reset_db=args.reset_db
        )
        
        if not chatbot or not openkm_sync:
            return 1
        
        # Run interactive chat unless disabled
        if not args.no_chat:
            run_interactive_chat_with_openkm(chatbot, openkm_sync)
    
    except Exception as e:
        print(f"\n❌ Fatal Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
