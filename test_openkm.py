from openkm_client import OpenKMClient
import json

def main():
    print("=" * 70)
    print("OpenKM Python Integration Test")
    print("=" * 70)
    
    # Initialize client
    client = OpenKMClient()
    
    # Test 1: Connection test
    print("\n[Test 1] Testing connection...")
    if not client.test_connection():
        print("ERROR: Cannot connect to OpenKM. Check credentials and URL.")
        return
    
    # Test 2: List root folder contents
    print("\n[Test 2] Listing root folder contents...")
    items = client.get_folder_children('/okm:root')
    
    # Handle if items is a dict with a single item
    if isinstance(items, dict):
        items = [items]
    
    print(f"Found {len(items)} items in root folder:")
    for item in items[:5]:
        item_type = 'Folder' if item.get('folder') else 'Document'
        print(f"  - {item.get('name', 'Unknown')} (Type: {item_type})")
    
    # Test 3: Search for documents
    print("\n[Test 3] Searching for documents...")
    results = client.search_documents('test')
    if isinstance(results, dict):
        results = [results]
    print(f"Found {len(results)} documents matching 'test'")
    
    # Test 4: List all documents recursively
    print("\n[Test 4] Listing all documents recursively...")
    all_docs = client.list_all_documents_recursive('/okm:root')
    print(f"\nTotal documents found: {len(all_docs)}")
    
    if all_docs:
        print("\nFirst 5 documents:")
        for doc in all_docs[:5]:
            size_kb = doc['size'] / 1024 if doc['size'] > 0 else 0
            print(f"  - {doc['name']} ({doc['mimeType']}) - Size: {size_kb:.2f} KB")
        
        # Test 5: Download first document
        print("\n[Test 5] Testing single document download...")
        first_doc = all_docs[0]
        filepath = client.download_document_to_file(first_doc['uuid'])
        if filepath:
            print(f"✓ Successfully saved to: {filepath}")
        
        # Test 6: Download all documents (optional)
        print("\n[Test 6] Download all documents? (y/n)")
        choice = input().strip().lower()
        if choice == 'y':
            downloaded = client.download_all_documents('/okm:root', 'documents')
            print(f"\nDownloaded {len(downloaded)} files:")
            for item in downloaded[:10]:
                print(f"  - {item['filepath']}")
    else:
        print("\nNo documents found in OpenKM. Please upload some documents first.")
    
    print("\n" + "=" * 70)
    print("All tests completed!")
    print("=" * 70)

if __name__ == "__main__":
    main()
