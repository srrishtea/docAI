"""
OpenKM Document Synchronization Module
Handles downloading and tracking documents from OpenKM DMS
"""
import os
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

from openkm_client import OpenKMClient

# Load environment variables
load_dotenv()


class OpenKMSync:
    """Handles synchronization of documents from OpenKM to local storage"""
    
    def __init__(
        self, 
        output_dir: str = None,
        sync_folder: str = None,
        file_types: List[str] = None
    ):
        """
        Initialize OpenKM synchronization.
        
        Args:
            output_dir: Local directory to store downloaded documents
            sync_folder: OpenKM folder to sync from
            file_types: List of file extensions to sync (e.g., ['pdf', 'PDF'])
        """
        self.client = OpenKMClient()
        self.output_dir = Path(output_dir or os.getenv('OPENKM_DOWNLOAD_DIR', 'dataset'))
        self.sync_folder = sync_folder or os.getenv('OPENKM_SYNC_FOLDER', '/okm:root')
        
        # Parse file types from env or use default
        file_types_env = os.getenv('OPENKM_FILE_TYPES', 'pdf,PDF')
        self.file_types = file_types or file_types_env.split(',')
        
        # Metadata tracking file
        self.metadata_file = self.output_dir / '.openkm_metadata.json'
        self.metadata = self._load_metadata()
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"🔄 OpenKM Sync initialized")
        print(f"   Source folder: {self.sync_folder}")
        print(f"   Output directory: {self.output_dir}")
        print(f"   File types: {', '.join(self.file_types)}")
    
    def _load_metadata(self) -> Dict:
        """Load metadata from previous sync"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️  Could not load metadata: {e}")
                return {}
        return {}
    
    def _save_metadata(self):
        """Save metadata after sync"""
        try:
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, indent=2, ensure_ascii=False)
            print(f"✅ Metadata saved to {self.metadata_file}")
        except Exception as e:
            print(f"⚠️  Could not save metadata: {e}")
    
    def _should_download(self, doc_info: Dict, incremental: bool = False) -> bool:
        """
        Determine if a document should be downloaded.
        
        Args:
            doc_info: Document information from OpenKM
            incremental: If True, skip documents that haven't changed
            
        Returns:
            True if document should be downloaded
        """
        doc_uuid = doc_info['uuid']
        doc_name = doc_info['name']
        doc_modified = doc_info.get('modified', '')
        
        # Check file type
        extension = Path(doc_name).suffix.lstrip('.')
        if extension not in self.file_types:
            return False
        
        # If not incremental, download everything
        if not incremental:
            return True
        
        # Check if document exists in metadata
        if doc_uuid not in self.metadata:
            print(f"   📥 New document: {doc_name}")
            return True
        
        # Check if document was modified
        if doc_modified and self.metadata[doc_uuid].get('modified') != doc_modified:
            print(f"   🔄 Modified document: {doc_name}")
            return True
        
        print(f"   ⏭️  Skipping unchanged: {doc_name}")
        return False
    
    def sync_documents(self, incremental: bool = False) -> List[Dict]:
        """
        Sync documents from OpenKM to local storage.
        
        Args:
            incremental: If True, only download new/modified documents
            
        Returns:
            List of downloaded document information
        """
        print(f"\n{'='*80}")
        print(f"🚀 Starting OpenKM Document Sync")
        print(f"   Mode: {'Incremental' if incremental else 'Full Sync'}")
        print(f"{'='*80}\n")
        
        # Test connection first
        if not self.client.test_connection():
            print("❌ Cannot connect to OpenKM. Please check your configuration.")
            return []
        
        # Get all documents from OpenKM
        print(f"📂 Scanning OpenKM folder: {self.sync_folder}")
        all_documents = self.client.list_all_documents_recursive(self.sync_folder)
        
        if not all_documents:
            print("⚠️  No documents found in OpenKM")
            return []
        
        print(f"✅ Found {len(all_documents)} total documents in OpenKM")
        
        # Filter documents to download
        documents_to_download = [
            doc for doc in all_documents 
            if self._should_download(doc, incremental)
        ]
        
        if not documents_to_download:
            print("\n✅ All documents are up to date. Nothing to download.")
            return []
        
        print(f"\n📥 Downloading {len(documents_to_download)} documents...")
        
        downloaded_files = []
        
        for i, doc_info in enumerate(documents_to_download, 1):
            doc_uuid = doc_info['uuid']
            doc_name = doc_info['name']
            doc_path = doc_info['path']
            
            print(f"\n[{i}/{len(documents_to_download)}] Processing: {doc_name}")
            
            try:
                # Download document
                content = self.client.get_document_content(doc_uuid)
                
                if not content:
                    print(f"   ❌ Failed to download: {doc_name}")
                    continue
                
                # Save to file
                filepath = self.output_dir / doc_name
                
                # Handle filename conflicts
                counter = 1
                original_filepath = filepath
                while filepath.exists() and incremental:
                    stem = original_filepath.stem
                    suffix = original_filepath.suffix
                    filepath = self.output_dir / f"{stem}_{counter}{suffix}"
                    counter += 1
                
                with open(filepath, 'wb') as f:
                    f.write(content)
                
                print(f"   ✅ Saved to: {filepath.name}")
                
                # Update metadata
                self.metadata[doc_uuid] = {
                    'uuid': doc_uuid,
                    'name': doc_name,
                    'path': doc_path,
                    'local_file': str(filepath.name),
                    'size': doc_info.get('size', 0),
                    'mimeType': doc_info.get('mimeType', ''),
                    'created': doc_info.get('created', ''),
                    'modified': doc_info.get('modified', ''),
                    'downloaded_at': datetime.now().isoformat(),
                    'openkm_url': f"{self.client.base_url}/frontend/index.jsp?uuid={doc_uuid}"
                }
                
                downloaded_files.append({
                    'filepath': str(filepath),
                    'metadata': self.metadata[doc_uuid]
                })
                
            except Exception as e:
                print(f"   ❌ Error downloading {doc_name}: {e}")
                continue
        
        # Save metadata
        self._save_metadata()
        
        print(f"\n{'='*80}")
        print(f"✅ Sync Complete!")
        print(f"   Downloaded: {len(downloaded_files)} documents")
        print(f"   Location: {self.output_dir}")
        print(f"{'='*80}\n")
        
        return downloaded_files
    
    def get_document_metadata(self, uuid: str = None, filename: str = None) -> Optional[Dict]:
        """
        Get OpenKM metadata for a document.
        
        Args:
            uuid: OpenKM document UUID
            filename: Local filename
            
        Returns:
            Document metadata dict or None
        """
        if uuid:
            return self.metadata.get(uuid)
        
        if filename:
            for doc_uuid, doc_meta in self.metadata.items():
                if doc_meta.get('local_file') == filename:
                    return doc_meta
        
        return None
    
    def get_openkm_url(self, uuid: str = None, filename: str = None) -> Optional[str]:
        """
        Get OpenKM web interface URL for a document.
        
        Args:
            uuid: OpenKM document UUID
            filename: Local filename
            
        Returns:
            OpenKM URL string or None
        """
        metadata = self.get_document_metadata(uuid, filename)
        if metadata:
            return metadata.get('openkm_url')
        return None
    
    def search_in_openkm(self, keywords: str) -> List[Dict]:
        """
        Search documents in OpenKM by keywords.
        
        Args:
            keywords: Search keywords
            
        Returns:
            List of matching documents
        """
        print(f"\n🔍 Searching OpenKM for: '{keywords}'")
        results = self.client.search_documents(keywords)
        
        if results:
            print(f"✅ Found {len(results)} documents")
            for i, doc in enumerate(results, 1):
                print(f"   {i}. {doc.get('document', {}).get('path', 'Unknown')}")
        else:
            print("⚠️  No documents found")
        
        return results
    
    def clean_local_cache(self):
        """Remove all downloaded documents and metadata"""
        try:
            # Remove all PDF files
            for file in self.output_dir.glob("*.pdf"):
                file.unlink()
                print(f"🗑️  Removed: {file.name}")
            
            # Remove metadata
            if self.metadata_file.exists():
                self.metadata_file.unlink()
                print(f"🗑️  Removed metadata file")
            
            self.metadata = {}
            print("✅ Local cache cleaned")
            
        except Exception as e:
            print(f"❌ Error cleaning cache: {e}")


def main():
    """Command-line interface for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Sync documents from OpenKM")
    parser.add_argument('--incremental', action='store_true', help='Only download new/modified documents')
    parser.add_argument('--folder', type=str, help='OpenKM folder to sync')
    parser.add_argument('--output', type=str, help='Output directory')
    parser.add_argument('--clean', action='store_true', help='Clean local cache')
    parser.add_argument('--search', type=str, help='Search documents by keywords')
    
    args = parser.parse_args()
    
    sync = OpenKMSync(output_dir=args.output, sync_folder=args.folder)
    
    if args.clean:
        sync.clean_local_cache()
    elif args.search:
        sync.search_in_openkm(args.search)
    else:
        sync.sync_documents(incremental=args.incremental)


if __name__ == "__main__":
    main()
