
from app.rag.generator import generate_document_answer


questions = [
    "What is the hemoglobin level?",
    "What is the RBC count?",
    "Which medication is mentioned in the document?",
    "What is the patient's cholesterol level?"
]

for question in questions:

    print("\nQuestion:", question)

    result = generate_document_answer(
        question=question,
        document_id=3
    )

    print("\nAnswer:")
    print(result["answer"])

    print("\nSources:")
    for source in result["sources"]:
        print(
            f"Page {source['page_number']}, "
            f"Chunk {source['chunk_index']}"
        )

    print("=" * 50)
