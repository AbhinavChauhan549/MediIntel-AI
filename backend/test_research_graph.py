
from app.agents.graph import research_graph


test_input = {
    "question": (
        "What risk factors for Type 2 diabetes "
        "were reported in this article?"
    ),

    "article": {
        "title": "Risk Factors for Type 2 Diabetes",
        "authors": "Not available",
        "journal": "Not available",
        "publication_year": None,
        "source": "Test",
        "pmid": None,
        "doi": None,
        "url": None,

        "abstract": """
        Background: Type 2 diabetes is a major public health concern.

        Methods: This observational study investigated the
        association between lifestyle factors and Type 2 diabetes.

        Results: Higher body mass index and physical inactivity
        were associated with increased risk of Type 2 diabetes.

        Conclusion: Lifestyle factors may contribute to the
        development of Type 2 diabetes.
        """
    },

    "conversation_history": [],
    "errors": []
}


# Execute complete LangGraph workflow
result = research_graph.invoke(test_input)
print("\nGrounding Verification:")
print(result.get("grounding_result"))

print("\nCorrection Attempts:")
print(result.get("correction_attempts", 0))

print("\nFinal Validation Errors:")
print(result.get("errors", []))

print("\nMEDIINTEL LANGGRAPH RESULT")
print("============================")

print("\nQuery Analysis:")
print(result["query_analysis"])

print("\nExtracted Evidence:")
print(result["extracted_evidence"])

print("\nCritical Analysis:")
print(result["critical_analysis"])

print("\nFinal Research Answer:")
print(result["research_answer"])

print("\nValidation Errors:")
print(result.get("errors", []))
print("\nGrounding Verification:")
print(result.get("grounding_result", "NOT EXECUTED"))

grounding = result.get("grounding_result", {})

if grounding:
    print("\nGrounded:", grounding.get("grounded"))
    print("Unsupported Claims:", grounding.get("unsupported_claims"))
    print("Correction Guidance:", grounding.get("correction_guidance"))
    print("Verification Summary:", grounding.get("verification_summary"))

assert grounding, "Grounding verifier was not executed."

assert isinstance(
    grounding.get("grounded"), bool
), "Invalid grounding result."

if grounding["grounded"]:
    assert not grounding.get("unsupported_claims"), (
        "Grounded answer contains unsupported claims."
    )