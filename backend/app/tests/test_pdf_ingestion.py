import os
import sys
import tempfile
import pytest

os.environ["APP_ENV"] = "test"

# Add project root to sys.path before importing backend modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend.app.core.config import settings
from backend.app.services.ingestion import parse_pdf, build_pdf_structural_tree, Document, RecursiveCharacterTextSplitter
from backend.app.services.retrieval import VectorRetriever
from backend.app.main import app

def create_sample_pdf(file_path: str) -> str:
    """Helper to generate a valid multi-page PDF file with test text content."""
    pdf_content = b"%PDF-1.4\n"
    pdf_content += b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    pdf_content += b"2 0 obj\n<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>\nendobj\n"
    pdf_content += b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R /Resources << /Font << /F1 6 0 R >> >> >>\nendobj\n"
    pdf_content += b"4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 7 0 R /Resources << /Font << /F1 6 0 R >> >> >>\nendobj\n"
    pdf_content += b"5 0 obj\n<< /Length 73 >>\nstream\nBT\n/F1 12 Tf\n100 700 Td\n(Chapter 1: Enterprise PDF Ingestion Test Specifications) Tj\nET\nendstream\nendobj\n"
    pdf_content += b"6 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    pdf_content += b"7 0 obj\n<< /Length 68 >>\nstream\nBT\n/F1 12 Tf\n100 700 Td\n(Chapter 2: Security & Size Limits Verification Page) Tj\nET\nendstream\nendobj\n"
    pdf_content += b"xref\n0 8\n0000000000 65535 f \n0000000009 00000 n \n0000000062 00000 n \n0000000127 00000 n \n0000000256 00000 n \n0000000385 00000 n \n0000000508 00000 n \n0000000586 00000 n \ntrailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n704\n%%EOF\n"
    
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(pdf_content)
    return file_path

def test_pdf_parsing_and_tree():
    """Test parse_pdf and build_pdf_structural_tree functions."""
    temp_dir = tempfile.mkdtemp()
    pdf_path = os.path.join(temp_dir, "test_manual.pdf")
    create_sample_pdf(pdf_path)

    # 1. Test parse_pdf
    docs = parse_pdf(pdf_path)
    assert len(docs) == 2, f"Expected 2 pages extracted, got {len(docs)}"
    assert "Enterprise PDF Ingestion" in docs[0].text
    assert docs[0].metadata["chunk_index"] == 0
    assert docs[1].metadata["chunk_index"] == 1

    # 2. Test build_pdf_structural_tree
    tree = build_pdf_structural_tree(pdf_path)
    assert tree.type == "document"
    assert len(tree.children) == 2
    assert "Chapter 1" in tree.children[0].title
    print("SUCCESS: parse_pdf and build_pdf_structural_tree passed.")

def test_pdf_vector_ingestion():
    """Test VectorRetriever with PDF chunks to verify unique IDs."""
    temp_dir = tempfile.mkdtemp()
    pdf_path = os.path.join(temp_dir, "test_manual.pdf")
    create_sample_pdf(pdf_path)

    raw_docs = parse_pdf(pdf_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(raw_docs)
    for idx, c in enumerate(chunks):
        c.metadata["chunk_index"] = idx

    vector_retriever = VectorRetriever(
        persist_directory=settings.chroma_db_path,
        api_key=settings.gemini_api_key,
        embedding_model=settings.embedding_model
    )
    
    # Should complete without throwing duplicate ID ChromaDB errors
    vector_retriever.add_documents(chunks)
    print("SUCCESS: PDF chunks added to ChromaDB vector store without ID collisions.")

def test_api_ingest_pdf_and_size_limit():
    """Test /api/ingest API endpoint for PDF upload and file size validation."""
    client = TestClient(app)
    
    # Setup mock admin API Key record in database
    from backend.app.services import database
    test_key = "pdf_test_admin_key_123"
    database.add_api_key(test_key, "Admin")

    temp_dir = tempfile.mkdtemp()
    pdf_path = os.path.join(temp_dir, "api_test.pdf")
    create_sample_pdf(pdf_path)

    # 1. Test successful PDF upload
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/ingest?session_id=test_pdf_session",
            headers={"X-API-Key": test_key},
            files={"file": ("api_test.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200, f"Upload failed: {response.text}"
    data = response.json()
    assert data["status"] == "success"
    assert data["file_details"]["file_type"] == "PDF"
    assert data["file_details"]["has_structural_tree"] is True
    print("SUCCESS: POST /api/ingest PDF upload successful.")

    # 2. Test File Size Exception (oversized upload > max_upload_size_mb)
    orig_max = settings.max_upload_size_mb
    settings.max_upload_size_mb = 0  # Force limit to 0MB for testing
    try:
        with open(pdf_path, "rb") as f:
            response = client.post(
                "/api/ingest?session_id=test_pdf_session",
                headers={"X-API-Key": test_key},
                files={"file": ("api_test.pdf", f, "application/pdf")}
            )
        assert response.status_code == 413, f"Expected 413 Payload Too Large, got {response.status_code}"
        print("SUCCESS: File size limit exception (HTTP 413) enforced correctly.")
    finally:
        settings.max_upload_size_mb = orig_max

if __name__ == "__main__":
    test_pdf_parsing_and_tree()
    test_pdf_vector_ingestion()
    test_api_ingest_pdf_and_size_limit()
    print("\nALL AUTOMATED PDF INGESTION & SIZE EXCEPTION TESTS PASSED SUCCESSFULLY!")
