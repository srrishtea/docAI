"""
PDF Loading and Text Processing Module
"""
import fitz
import pandas as pd
from pathlib import Path
from tqdm.auto import tqdm
from typing import List, Dict
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader

import config


def text_formatter(text: str) -> str:
    """
    Performs minor formatting on text.
    
    Args:
        text: Raw text string
        
    Returns:
        Cleaned text with newlines replaced by spaces
    """
    cleaned_text = text.replace("\n", " ").strip()
    return cleaned_text


def open_and_read_pdf(pdf_path: str, source_name: str) -> List[Dict]:
    """
    Opens a PDF file, reads its text content page by page, with source tracking.
    
    Args:
        pdf_path: Path to the PDF file
        source_name: Name of the source document
        
    Returns:
        List of dictionaries containing page text and metadata
    """
    doc = fitz.open(pdf_path)
    pages_and_texts = []
    
    for page_number, page in tqdm(enumerate(doc), desc=f"Reading {source_name}"):
        text = page.get_text()  # Extract plain text (no images)
        text = text_formatter(text)
        
        pages_and_texts.append({
            "page_number": page_number,
            "source": source_name,  
            "page_char_count": len(text),
            "page_word_count": len(text.split(" ")),
            "page_sentence_count_raw": len(text.split(". ")),
            "page_token_count": len(text) / 4, 
            "text": text
        })
    
    return pages_and_texts


def load_pdfs_from_directory(pdf_dir: Path = None) -> List[Document]:
    """
    Load all PDF files from a directory using LangChain's DirectoryLoader.
    
    Args:
        pdf_dir: Path to directory containing PDFs (defaults to config.DATASET_DIR)
        
    Returns:
        List of LangChain Document objects
    """
    if pdf_dir is None:
        pdf_dir = config.DATASET_DIR
    
    # Ensure directory exists
    pdf_dir = Path(pdf_dir)
    if not pdf_dir.exists():
        raise FileNotFoundError(f"PDF directory not found: {pdf_dir}")
    
    # Check if there are any PDFs
    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise ValueError(f"No PDF files found in {pdf_dir}")
    
    print(f"📂 Found {len(pdf_files)} PDF files in {pdf_dir}")
    
    loader = DirectoryLoader(
        str(pdf_dir),
        glob="*.pdf",  
        loader_cls=PyPDFLoader, 
        show_progress=True,
        use_multithreading=True, 
        max_concurrency=4 
    )
    
    documents = loader.load()
    
    print(f"✅ Loaded {len(documents)} document pages")
    if documents:
        print(f"📄 Sample metadata: {documents[0].metadata}")
    
    return documents


def create_statistics_dataframe(documents: List[Document]) -> pd.DataFrame:
    """
    Create a pandas DataFrame with statistics about loaded documents.
    
    Args:
        documents: List of LangChain Document objects
        
    Returns:
        DataFrame with document statistics
    """
    all_pages_and_texts = []
    
    for doc in documents:
        # Handle both Windows and Unix path separators
        source_name = doc.metadata.get('source', 'Unknown').replace('\\', '/').split('/')[-1]
        page_number = doc.metadata.get('page', 0)
        text = text_formatter(doc.page_content) 
        
        all_pages_and_texts.append({
            "page_number": page_number,
            "source": source_name,
            "page_char_count": len(text),
            "page_word_count": len(text.split(" ")),
            "page_sentence_count_raw": len(text.split(". ")),
            "page_token_count": len(text) / 4,
            "text": text
        })
    
    df = pd.DataFrame(all_pages_and_texts)
    
    print(f"\n📊 Dataset Statistics by Source:")
    print(df.groupby('source')[['page_char_count', 'page_word_count']].agg(['sum', 'mean']))
    
    return df


def split_documents_into_chunks(documents: List[Document]) -> List[Document]:
    """
    Split documents into smaller chunks for embedding.
    
    Args:
        documents: List of LangChain Document objects
        
    Returns:
        List of chunked Document objects
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE, 
        chunk_overlap=config.CHUNK_OVERLAP, 
        length_function=len,
        separators=config.TEXT_SEPARATORS
    )
    
    text_chunks = text_splitter.split_documents(documents)
    chunk_lengths = [len(chunk.page_content) for chunk in text_chunks]
    
    print(f"\n✂️  Created {len(text_chunks)} chunks from {len(documents)} document pages")
    print(f"📏 Chunk statistics:")
    print(f"   - Min: {min(chunk_lengths)} chars")
    print(f"   - Max: {max(chunk_lengths)} chars")
    print(f"   - Avg: {sum(chunk_lengths)/len(chunk_lengths):.0f} chars")
    
    return text_chunks


def process_pdfs(pdf_dir: Path = None) -> tuple[List[Document], List[Document], pd.DataFrame]:
    """
    Complete PDF processing pipeline: load, analyze, and chunk documents.
    
    Args:
        pdf_dir: Path to directory containing PDFs
        
    Returns:
        Tuple of (original_documents, text_chunks, statistics_dataframe)
    """
    print("🚀 Starting PDF processing pipeline...\n")
    
    # Load documents
    documents = load_pdfs_from_directory(pdf_dir)
    
    # Create statistics
    df = create_statistics_dataframe(documents)
    
    # Split into chunks
    text_chunks = split_documents_into_chunks(documents)
    
    print("\n✅ PDF processing complete!")
    
    return documents, text_chunks, df
