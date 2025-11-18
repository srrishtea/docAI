"""
RAG Chatbot Module - Main RAG logic with conversation memory
"""
from typing import List, Dict, Tuple, Optional
from langchain.memory import ConversationBufferMemory
from langchain.schema import HumanMessage, AIMessage

import config
from embeddings import EmbeddingGenerator
from vector_store import VectorStore
from llm_model import LLMModel


class RAGChatbot:
    """Main RAG chatbot with conversation memory and hallucination prevention"""
    
    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        vector_store: VectorStore,
        llm_model: LLMModel,
        similarity_threshold: float = None
    ):
        """
        Initialize RAG chatbot.
        
        Args:
            embedding_generator: EmbeddingGenerator instance
            vector_store: VectorStore instance
            llm_model: LLMModel instance
            similarity_threshold: Minimum similarity score for relevance
        """
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store
        self.llm_model = llm_model
        self.similarity_threshold = similarity_threshold or config.SIMILARITY_THRESHOLD
        
        # Initialize conversation memory
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer",
            input_key="question",
            max_token_limit=config.MAX_MEMORY_TOKEN_LIMIT
        )
        
        print("✅ RAG Chatbot initialized!")
    
    def rewrite_question(self, question: str) -> str:
        """
        Convert follow-up questions into standalone questions using LLM.
        
        Args:
            question: Original question
            
        Returns:
            Rewritten standalone question
        """
        chat_history = self.memory.load_memory_variables({}).get("chat_history", [])
        
        # If no history, return original question
        if not chat_history or len(chat_history) == 0:
            return question
        
        # Build history text from recent conversation
        history_text = ""
        for msg in chat_history[-4:]:  
            if isinstance(msg, HumanMessage):
                history_text += f"Q: {msg.content[:100]}\n"
            elif isinstance(msg, AIMessage):
                history_text += f"A: {msg.content[:100]}\n"
        
        # Create rewrite prompt
        rewrite_messages = [
            {
                "role": "system",
                "content": "Rewrite the follow-up question to be standalone. Output ONLY the rewritten question - no explanations."
            },
            {
                "role": "user",
                "content": f"""Context:
{history_text}
Current question: {question}

Rewritten standalone question:"""
            }
        ]
        
        # Generate rewritten question
        rewritten = self.llm_model.generate_short(rewrite_messages, max_new_tokens=30, temperature=0.1)
        
        # Clean up response
        rewritten = rewritten.split('\n')[0].strip()
        
        # Validate rewrite
        if (len(rewritten) > 250 or 
            len(rewritten) < 5 or
            "assistant" in rewritten.lower() or
            "context:" in rewritten.lower() or
            rewritten.count("?") > 2):
            print(f"⚠️  Rewrite validation failed, using original")
            return question
        
        print(f"🔄 Rewritten: {rewritten}")
        return rewritten
    
    def query(
        self,
        question: str,
        n_results: int = None,
        max_new_tokens: int = None,
        temperature: float = None,
        use_rewrite: bool = True
    ) -> Tuple[str, List[Dict]]:
        """
        Query RAG with multi-turn conversation and hallucination prevention.
        
        Args:
            question: Current user question
            n_results: Number of retrieved chunks
            max_new_tokens: Max tokens to generate
            temperature: Sampling temperature
            use_rewrite: Whether to rewrite follow-up questions
            
        Returns:
            Tuple of (answer, sources)
        """
        n_results = n_results or config.DEFAULT_N_RESULTS
        
        # Step 1: Rewrite question if needed
        retrieval_question = question
        if use_rewrite:
            chat_history = self.memory.load_memory_variables({}).get("chat_history", [])
            if len(chat_history) > 0:
                retrieval_question = self.rewrite_question(question)
        
        # Step 2: Generate query embedding
        query_embedding = self.embedding_generator.encode_query(retrieval_question)
        
        # Step 3: Retrieve relevant documents
        results = self.vector_store.query(
            query_embedding=query_embedding,
            n_results=n_results
        )
        
        retrieved_docs = results['documents'][0]
        retrieved_metadata = results['metadatas'][0]
        distances = results['distances'][0]
        
        # Calculate similarities (1 - distance)
        similarities = [1 - dist for dist in distances]
        
        # Step 4: Filter by similarity threshold
        relevant_results = [
            (doc, meta, sim) 
            for doc, meta, sim in zip(retrieved_docs, retrieved_metadata, similarities)
            if sim >= self.similarity_threshold
        ]
        
        # Step 5: Handle no relevant results
        if not relevant_results:
            no_context_answer = "I cannot find relevant information in the provided documents to answer this question. Please ask something related to the document content."
            
            self.memory.save_context(
                {"question": question},
                {"answer": no_context_answer}
            )
            
            return no_context_answer, []
        
        # Step 6: Prepare context from relevant results
        filtered_docs = [item[0] for item in relevant_results]
        filtered_metadata = [item[1] for item in relevant_results]
        filtered_similarities = [item[2] for item in relevant_results]
        
        context = "\n\n".join([
            f"[Source: {meta['source']}, Page {meta.get('page', 0) + 1}]\n{doc}"
            for doc, meta in zip(filtered_docs, filtered_metadata)
        ])
        
        # Step 7: Build messages with conversation history
        messages = [
            {
                "role": "system",
                "content": """You are a helpful AI assistant specialized in answering questions based strictly on provided context.

STRICT RULES:
1. Answer ONLY using information explicitly stated in the Context section
2. If the context doesn't contain the answer, respond with: "I cannot find this information in the provided documents."
3. DO NOT use your general knowledge or training data
4. DO NOT make up information, names, dates, or facts
5. When referencing information, cite the source document

If the question is outside the scope of the provided documents, politely decline to answer."""
            }
        ]
        
        # Add conversation history
        chat_history = self.memory.load_memory_variables({}).get("chat_history", [])
        for msg in chat_history[-config.MAX_CHAT_HISTORY_PAIRS:]: 
            if isinstance(msg, HumanMessage):
                messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                messages.append({"role": "assistant", "content": msg.content})
        
        # Add current question with context
        messages.append({
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {question}"
        })
        
        # Step 8: Generate answer
        answer = self.llm_model.generate(
            messages,
            max_new_tokens=max_new_tokens,
            temperature=temperature
        )
        
        # Step 9: Save to memory
        self.memory.save_context(
            {"question": question},
            {"answer": answer}
        )
        
        # Step 10: Prepare sources
        sources = [
            {
                'source': meta.get('source', 'Unknown'),
                'page': meta.get('page', 0) + 1,
                'similarity': sim,
                'text_preview': doc[:100]
            }
            for doc, meta, sim in zip(filtered_docs, filtered_metadata, filtered_similarities)
        ]
        
        return answer, sources
    
    def clear_memory(self):
        """Clear conversation history"""
        self.memory.clear()
        print("🗑️  Conversation history cleared")
    
    def get_chat_history_length(self) -> int:
        """Get the number of conversation turns"""
        chat_history = self.memory.load_memory_variables({}).get("chat_history", [])
        return len(chat_history) // 2
