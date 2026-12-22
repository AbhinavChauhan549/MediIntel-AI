
from app.agents.nodes.query_analyzer import analyze_research_query
from app.agents.nodes.evidence_extractor import extract_research_evidence
from app.agents.nodes.critical_analyzer import analyze_research_evidence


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
test_state.update(
    analyze_research_query(test_state)
)


# Agent 2: Evidence Extraction
test_state.update(
    extract_research_evidence(test_state)
)


# Agent 3: Critical Analysis
test_state.update(
    analyze_research_evidence(test_state)
)


print("\nCRITICAL ANALYSIS")
print("====================")

analysis = test_state["critical_analysis"]

print("\nEvidence sufficiency:")
print(analysis["evidence_sufficiency"])

print("\nLimitations:")
for item in analysis["limitations"]:
    print("-", item)

print("\nConflicting evidence:")
for item in analysis["conflicting_evidence"]:
    print("-", item)

print("\nAnalysis:")
print(analysis["analysis"])
