
from app.rag.retriever import retrieve_context


question = "What is the hemoglobin level?"

result = retrieve_context(
    question=question,
    document_id=3,
    top_k=5
)

print("\nRetrieved context:")
print(result["context"])

print("\nSources:")

for source in result["sources"]:
    print(
        f"Page: {source['page_number']} | "
        f"Chunk: {source['chunk_index']} | "
        f"Distance: {source['distance']}"
    )
