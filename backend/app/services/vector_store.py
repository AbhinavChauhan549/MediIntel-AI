
# from pathlib import Path

# import chromadb

# from app.rag.embeddings import generate_embeddings


# # backend directory
# BASE_DIR = Path(__file__).resolve().parents[2]

# # Persistent ChromaDB storage
# CHROMA_PATH = BASE_DIR / "chroma_db"

# # Initialize ChromaDB client
# client = chromadb.PersistentClient(
#     path=str(CHROMA_PATH)
# )

# # Create or access the collection
# collection = client.get_or_create_collection(
#     name="medical_documents",
#     metadata={"hnsw:space": "cosine"}
# )


# def store_document_chunks(
#     document_id: int,
#     chunks: list[dict]
# ):
#     """
#     Store document chunks and their embeddings.

#     Each chunk should contain:
#     {
#         "text": "...",
#         "page_number": 1,
#         "chunk_index": 0
#     }
#     """

#     if not chunks:
#         return 0

#     texts = [chunk["text"] for chunk in chunks]

#     embeddings = generate_embeddings(texts)

#     ids = [
#         f"doc_{document_id}_chunk_{chunk['chunk_index']}"
#         for chunk in chunks
#     ]

#     metadatas = [
#         {
#             "document_id": document_id,
#             "page_number": chunk["page_number"],
#             "chunk_index": chunk["chunk_index"]
#         }
#         for chunk in chunks
#     ]

#     collection.upsert(
#         ids=ids,
#         documents=texts,
#         embeddings=embeddings,
#         metadatas=metadatas
#     )

#     return len(chunks)


# def search_document_chunks(
#     query: str,
#     document_id: int,
#     top_k: int = 5
# ):
#     """Retrieve the most relevant chunks for one document."""

#     query_embedding = generate_embeddings([query])[0]

#     results = collection.query(
#         query_embeddings=[query_embedding],
#         n_results=top_k,
#         where={"document_id": document_id}
#     )

#     return results

from pathlib import Path

import chromadb

from app.rag.embeddings import generate_embeddings


BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_PATH = BASE_DIR / "chroma_db"

client = chromadb.PersistentClient(path=str(CHROMA_PATH))

collection = client.get_or_create_collection(
    name="medical_documents",
    metadata={"hnsw:space": "cosine"}
)


def store_document_chunks(
    document_id: int,
    chunks: list[dict]
):
    if not chunks:
        return 0

    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    ids = [
        f"doc_{document_id}_chunk_{chunk['chunk_index']}"
        for chunk in chunks
    ]

    metadatas = [
        {
            "document_id": document_id,
            "page_number": chunk["page_number"],
            "page_id": chunk["page_id"],
            "chunk_index": chunk["chunk_index"]
        }
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


def delete_document_chunks(document_id: int):
    """Delete all indexed chunks belonging to a document."""

    collection.delete(
        where={"document_id": document_id}
    )


def search_document_chunks(
    query: str,
    document_id: int,
    top_k: int = 5
):
    query_embedding = generate_embeddings([query])[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"document_id": document_id}
    )

    return results
