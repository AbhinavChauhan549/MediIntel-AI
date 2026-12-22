from app.core.llm import gemini_llm

if gemini_llm is None:
    print("Gemini API key is not configured.")
else:
    response = gemini_llm.invoke(
        "Explain RAG in two sentences."
    )

    print("Gemini response:")
    print(response.content)
    