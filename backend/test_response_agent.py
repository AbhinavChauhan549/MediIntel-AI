
from app.agents.nodes.query_analyzer import analyze_research_query
from app.agents.nodes.evidence_extractor import extract_research_evidence
from app.agents.nodes.critical_analyzer import analyze_research_evidence
from app.agents.nodes.response_generator import generate_research_response


test_state = {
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
    }
}


# Agent 1
test_state.update(
    analyze_research_query(test_state)
)

# Agent 2
test_state.update(
    extract_research_evidence(test_state)
)

# Agent 3
test_state.update(
    analyze_research_evidence(test_state)
)

# Agent 4
test_state.update(
    generate_research_response(test_state)
)


print("\nFINAL RESEARCH ANSWER")
print("========================")

answer = test_state["research_answer"]

print("\nAnswer:")
print(answer["answer"])

print("\nEvidence basis:")
print(answer["evidence_basis"])

print("\nLimitations:")

for item in answer["limitations"]:
    print("-", item)
