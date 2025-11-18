"""
Main Application - CLI Interface for DocAI RAG Chatbot
"""
import argparse
from pathlib import Path

import config
from pdf_loader import process_pdfs
from embeddings import EmbeddingGenerator
from vector_store import VectorStore
from llm_model import LLMModel
from rag_chatbot import RAGChatbot


def setup_rag_system(pdf_dir: Path = None, reset_db: bool = False) -> RAGChatbot:
    """
    Complete setup of the RAG system.
    
    Args:
        pdf_dir: Path to directory containing PDFs
        reset_db: Whether to reset the vector database
        
    Returns:
        Initialized RAGChatbot instance
    """
    print("=" * 80)
    print("🚀 DocAI RAG System Setup")
    print("=" * 80)
    
    # Ensure directories exist
    config.ensure_directories()
    
    # Step 1: Load and process PDFs
    print("\n📚 Step 1: Loading and processing PDFs...")
    documents, text_chunks, df = process_pdfs(pdf_dir)
    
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
    print("✅ RAG System Setup Complete!")
    print("=" * 80)
    
    return chatbot


def run_interactive_chat(chatbot: RAGChatbot):
    """
    Run interactive chat session.
    
    Args:
        chatbot: Initialized RAGChatbot instance
    """
    print("\n🤖 Advanced Multi-turn RAG Chatbot with Hallucination Prevention")
    print("Commands:")
    print("  - Type your question to chat")
    print("  - 'quit' or 'exit' to exit")
    print("  - 'clear' to reset conversation history")
    print("=" * 80)
    
    while True:
        try:
            question = input("\n🧑 You: ").strip()
            
            # Handle exit commands
            if question.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            # Handle clear command
            if question.lower() == 'clear':
                chatbot.clear_memory()
                continue
            
            # Skip empty input
            if not question:
                continue
            
            # Process question
            print("\n⏳ [Processing...]")
            
            answer, sources = chatbot.query(question)
            
            print(f"\n🤖 Assistant: {answer}")
            
            # Display sources
            if sources:
                print("\n📚 Sources:")
                for i, source in enumerate(sources, 1):
                    quality = "🟢" if source['similarity'] > 0.3 else "🟡" if source['similarity'] > 0.15 else "🔴"
                    print(f"{i}. {quality} {source['source']} (Page {source['page']}) - Relevance: {source['similarity']:.3f}")
                    print(f"   Preview: {source['text_preview']}...")
            else:
                print("\n⚠️  No relevant sources found - answer is based on rejection of irrelevant context")
            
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
    parser = argparse.ArgumentParser(description="DocAI RAG Chatbot")
    parser.add_argument(
        "--pdf-dir",
        type=str,
        default=None,
        help=f"Path to directory containing PDF files (default: {config.DATASET_DIR})"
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
    
    args = parser.parse_args()
    
    # Convert pdf_dir to Path if provided
    pdf_dir = Path(args.pdf_dir) if args.pdf_dir else None
    
    try:
        # Setup RAG system
        chatbot = setup_rag_system(pdf_dir=pdf_dir, reset_db=args.reset_db)
        
        # Run interactive chat unless disabled
        if not args.no_chat:
            run_interactive_chat(chatbot)
    
    except Exception as e:
        print(f"\n❌ Fatal Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
