import requests
from requests.auth import HTTPBasicAuth
import os
from dotenv import load_dotenv
import logging
from pathlib import Path

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OpenKMClient:
    """Client for interacting with OpenKM REST API"""
    
    def __init__(self):
        self.base_url = os.getenv('OPENKM_BASE_URL')
        self.username = os.getenv('OPENKM_USERNAME')
        self.password = os.getenv('OPENKM_PASSWORD')
        self.auth = HTTPBasicAuth(self.username, self.password)
        self.session = requests.Session()
        self.session.auth = self.auth
        
        logger.info(f"OpenKM Client initialized for {self.base_url}")
    
    def _make_request(self, endpoint, method='GET', params=None, data=None, headers=None, stream=False):
        """Generic method to make API requests with error handling"""
        url = f"{self.base_url}/services/rest/{endpoint}"
        
        if headers is None:
            headers = {"Accept": "application/json"}
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params, headers=headers, timeout=30, stream=stream)
            elif method == 'POST':
                response = self.session.post(url, params=params, data=data, headers=headers, timeout=30)
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP Error: {e.response.status_code} - {e.response.text}")
            raise
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection Error: {str(e)}")
            raise
        except requests.exceptions.Timeout as e:
            logger.error(f"Timeout Error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected Error: {str(e)}")
            raise
    
    def test_connection(self):
        """Test connection to OpenKM server"""
        try:
            response = self._make_request('folder/getChildren', params={'fldId': '/okm:root'})
            logger.info("✓ Successfully connected to OpenKM")
            return True
        except Exception as e:
            logger.error(f"✗ Failed to connect to OpenKM: {str(e)}")
            return False
    
    def get_folder_children(self, folder_id='/okm:root'):
        """
        Get all children (documents and folders) in a folder.
        Fixes parsing for /okm:root response.
        """
        try:
            response = self._make_request('folder/getChildren', params={'fldId': folder_id})
            data = response.json()
    
            # If at root, extract all subfolders from nested "folder" key
            if folder_id == '/okm:root' or folder_id.lower() == 'okm:root':
                if isinstance(data, list) and len(data) > 0 and 'folder' in data[0]:
                    data = data[0]['folder']
    
            # If it's a dict (single item), wrap in list for consistency
            if isinstance(data, dict):
                data = [data]
            return data
        except Exception as e:
            logger.error(f"✗ Failed to get folder children: {str(e)}")
            return []



    
    def get_document_content(self, doc_id):
        """Download document content by UUID or path"""
        try:
            response = self._make_request('document/getContent', params={'docId': doc_id}, stream=True)
            logger.info(f"✓ Downloaded document: {doc_id}")
            return response.content
        except Exception as e:
            logger.error(f"✗ Failed to download document: {str(e)}")
            return None
    
    def get_document_properties(self, doc_id):
        """Get document metadata/properties"""
        try:
            response = self._make_request('document/getProperties', params={'docId': doc_id})
            data = response.json()
            logger.info(f"✓ Retrieved properties for: {doc_id}")
            return data
        except Exception as e:
            logger.error(f"✗ Failed to get document properties: {str(e)}")
            return None
    
    def search_documents(self, keywords):
        """Search documents by keywords"""
        try:
            response = self._make_request('search/findByKeywords', params={'keyword': keywords})
            data = response.json()
        
            # Handle case where API returns single dict instead of list
            if isinstance(data, dict):
                data = [data]
        
            logger.info(f"✓ Found {len(data)} documents for keywords: {keywords}")
            return data
        except Exception as e:
            logger.error(f"✗ Search failed: {str(e)}")
            return []

    
    def list_all_documents_recursive(self, folder_id='/okm:root'):
        """Recursively list all documents in a folder and subfolders"""
        documents = []

        try:
            items = self.get_folder_children(folder_id)
            import json
            print("\nRaw API Response for /okm:root:")
            print(json.dumps(items, indent=2))


            for item in items:
                # Check if item is a document
                if item.get('document', False):
                    doc_info = {
                        'uuid': item.get('uuid', ''),
                        'path': item.get('path', ''),
                        'name': item.get('name', ''),
                        'mimeType': item.get('mimeType', ''),
                        'size': item.get('actualVersion', {}).get('size', 0),
                        'created': item.get('created', ''),
                        'modified': item.get('lastModified', '')
                    }
                    documents.append(doc_info)
                    logger.info(f"  Found document: {doc_info['path']}")

                # Check if item is a folder - recurse into it
                elif item.get('folder', False):
                    folder_path = item.get('path', '')
                    folder_uuid = item.get('uuid', '')

                    # Skip if both path and uuid are empty
                    if not folder_path and not folder_uuid:
                        logger.warning(f"  Skipping folder with missing path/uuid")
                        continue
                    
                    # Use UUID if path is empty
                    folder_id = folder_path if folder_path else folder_uuid

                    logger.info(f"  Scanning folder: {folder_id}")
                    documents.extend(self.list_all_documents_recursive(folder_id))

            return documents

        except Exception as e:
            logger.error(f"✗ Failed to list documents recursively: {str(e)}")
            return documents

    
    def download_document_to_file(self, doc_id, output_dir='documents'):
        """Download document and save to local file"""
        try:
            # Get document properties first
            props = self.get_document_properties(doc_id)
            if not props:
                return None
            
            filename = props.get('name', 'unknown')
            
            # Create output directory if it doesn't exist
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            
            # Download content
            content = self.get_document_content(doc_id)
            if not content:
                return None
            
            # Save to file
            filepath = os.path.join(output_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(content)
            
            logger.info(f"✓ Saved document to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"✗ Failed to download document to file: {str(e)}")
            return None
    
    def download_all_documents(self, folder_id='/okm:root', output_dir='documents'):
        """Download all documents from a folder recursively"""
        documents = self.list_all_documents_recursive(folder_id)
        downloaded_files = []
        
        logger.info(f"\nDownloading {len(documents)} documents...")
        
        for i, doc in enumerate(documents, 1):
            logger.info(f"[{i}/{len(documents)}] Downloading: {doc['name']}")
            filepath = self.download_document_to_file(doc['uuid'], output_dir)
            if filepath:
                downloaded_files.append({
                    'filepath': filepath,
                    'metadata': doc
                })
        
        logger.info(f"\n✓ Successfully downloaded {len(downloaded_files)} documents")
        return downloaded_files
