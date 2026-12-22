
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_page import DocumentPage
from app.rag.chunking import split_text
from app.services.vector_store import (
    delete_document_chunks,
    store_document_chunks
)


def index_document(
    db: Session,
    document_id: int
) -> dict:
    """
    Fetch extracted document pages from MySQL,
    split them into chunks and index them in ChromaDB.
    """

    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()

    if not pages:
        raise ValueError(
            "No extracted pages found for this document."
        )

    all_chunks = []
    chunk_index = 0

    for page in pages:

        page_chunks = split_text(
            page.extracted_text,
            chunk_size=1000,
            overlap=200
        )

        for text in page_chunks:
            all_chunks.append({
                "text": text,
                "page_number": page.page_number,
                "page_id": page.id,
                "chunk_index": chunk_index
            })

            chunk_index += 1

    if not all_chunks:
        raise ValueError(
            "Document pages contain no indexable text."
        )

    # Remove previous index only after new chunks
    # have been prepared successfully.
    delete_document_chunks(document_id)

    stored_count = store_document_chunks(
        document_id=document_id,
        chunks=all_chunks
    )

    return {
        "document_id": document_id,
        "pages_processed": len(pages),
        "chunks_created": stored_count,
        "status": "indexed"
    }
