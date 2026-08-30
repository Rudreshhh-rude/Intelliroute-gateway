import os, sys
from backend.app.core.config import settings
from backend.app.services.retrieval import VectorRetriever

def main():
    retriever = VectorRetriever(
        persist_directory=settings.chroma_db_path,
        api_key=settings.gemini_api_key,
        embedding_model="gemini-embedding-2"
    )
    # Query without any filters to test if chunks exist
    results = retriever.collection.query(
        query_texts=["RBI T+1 SLA"],
        n_results=5
    )
    import sys
    import json
    sys.stdout.reconfigure(encoding='utf-8')
    print("RAW RESULTS FROM CHROMADB:")
    print(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
