
from app.services.vector_store import collection

print("Total indexed chunks:", collection.count())

results = collection.get(
    where={"document_id": 3},
    include=["documents", "metadatas"]
)

for text, metadata in zip(
    results["documents"],
    results["metadatas"]
):
    print("\nPage:", metadata["page_number"])
    print("Chunk:", metadata["chunk_index"])
    print("Text:", text)
    print("-------------------------")
