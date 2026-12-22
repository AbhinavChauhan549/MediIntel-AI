
from app.services.vector_store import (
    store_document_chunks,
    search_document_chunks
)


# Sample medical document chunks
chunks = [
    {
        "text": "Hemoglobin level is 13.5 g/dL.",
        "page_number": 1,
        "chunk_index": 0
    },
    {
        "text": "RBC count is 4.8 million/cumm.",
        "page_number": 1,
        "chunk_index": 1
    },
    {
        "text": "Patient was prescribed Paracetamol 500 mg.",
        "page_number": 2,
        "chunk_index": 2
    }
]


# Store chunks
stored_count = store_document_chunks(
    document_id=3,
    chunks=chunks
)

print("Stored chunks:", stored_count)


# Search
results = search_document_chunks(
    query="What is the hemoglobin level?",
    document_id=3,
    top_k=2
)

print("\nSearch results:")

for text, metadata, distance in zip(
    results["documents"][0],
    results["metadatas"][0],
    results["distances"][0]
):
    print("Text:", text)
    print("Page:", metadata["page_number"])
    print("Distance:", distance)
    print("--------------------")
