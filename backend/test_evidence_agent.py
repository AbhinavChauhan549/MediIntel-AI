
from app.agents.nodes.query_analyzer import analyze_research_query
from app.agents.nodes.evidence_extractor import extract_research_evidence


test_state = {
    "question": (
        "What risk factors for Type 2 diabetes "
        "were reported in this article?"
    ),

    "article": {
        "title": "Risk Factors for Type 2 Diabetes",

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


# Agent 1: Query Analysis
query_result = analyze_research_query(test_state)

test_state.update(query_result)


# Agent 2: Evidence Extraction
evidence_result = extract_research_evidence(test_state)

test_state.update(evidence_result)


print("\nQUERY ANALYSIS")
print("====================")

print(test_state["query_analysis"])


print("\nEXTRACTED EVIDENCE")
print("====================")

for evidence in test_state["extracted_evidence"]["relevant_evidence"]:
    print("-", evidence)


print("\nMISSING INFORMATION")
print("====================")

for item in test_state["extracted_evidence"]["missing_information"]:
    print("-", item)


print("\nEVIDENCE SUMMARY")
print("====================")

print(test_state["extracted_evidence"]["evidence_summary"])
