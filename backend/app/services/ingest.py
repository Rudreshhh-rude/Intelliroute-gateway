import os
import sys
# Ensure backend directory is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, "../../.."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.app.services.ingestion import Document, RecursiveCharacterTextSplitter
from backend.app.services.retrieval import VectorRetriever
from backend.app.core.config import settings

def main():
    file_path = os.path.join(root_dir, "backend", "app", "data", "corpus.txt")
    if not os.path.exists(file_path):
        print(f"Error: {file_path} does not exist.")
        sys.exit(1)
        
    print(f"Reading corpus from {file_path}...")
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    print("Splitting text into chunks...")
    doc = Document(text=text, metadata={"source": "corpus.txt", "file_type": "txt"})
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents([doc])
    
    for idx, chunk in enumerate(chunks):
        if "chunk_index" not in chunk.metadata:
            chunk.metadata["chunk_index"] = idx
            
    print(f"Generated {len(chunks)} chunks. Initializing VectorRetriever...")
    
    retriever = VectorRetriever(
        persist_directory=settings.chroma_db_path,
        api_key=settings.gemini_api_key,
        embedding_model=settings.embedding_model
    )
    
    print("Adding documents to ChromaDB...")
    try:
        retriever.collection.delete(where={"source": "corpus.txt"})
        print("Cleared old chunks for corpus.txt")
    except Exception as e:
        print(f"Note: Could not delete old chunks: {e}")

    # Check for empty chunks and remove them just in case
    chunks = [c for c in chunks if c.text.strip()]
    print(f"Total valid chunks to ingest: {len(chunks)}")
    
    retriever.add_documents(chunks)
    
    print(f"Successfully ingested {len(chunks)} chunks into ChromaDB.")

if __name__ == "__main__":
    main()
