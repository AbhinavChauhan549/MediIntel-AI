
from app.services.vector_store import search_document_chunks


def retrieve_context(
    question: str,
    document_id: int,
    top_k: int = 5
) -> dict:
    """
    Retrieve relevant text chunks from one document.
    Return context and source metadata for answer generation.
    """

    results = search_document_chunks(
        query=question,
        document_id=document_id,
        top_k=top_k
    )

    documents = results.get("documents")
    metadatas = results.get("metadatas")
    distances = results.get("distances")

    if not documents or not documents[0]:
        return {
            "context": "",
            "sources": []
        }

    context_parts = []
    sources = []

    for text, metadata, distance in zip(
        documents[0],
        metadatas[0],
        distances[0]
    ):
        page_number = metadata["page_number"]

        context_parts.append(
            f"[Source: Page {page_number}]\n{text}"
        )

        sources.append({
            "page_number": page_number,
            "page_id": metadata["page_id"],
            "chunk_index": metadata["chunk_index"],
            "distance": distance,
            "text": text
        })

    return {
        "context": "\n\n".join(context_parts),
        "sources": sources
    }
