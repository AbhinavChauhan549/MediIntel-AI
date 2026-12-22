
from app.agents.nodes.critical_analyzer import (
    analyze_research_evidence
)


state = {
    "question": "What were its limitations?",

    "resolved_question": (
        "What were the limitations of the study examining "
        "the association between physical activity and type 2 diabetes?"
    ),

    "article": {
        "title": "Physical Activity and Type 2 Diabetes",
        "abstract": """
        This study examined the association between physical
        activity and type 2 diabetes.

        Higher physical activity was associated with a lower
        prevalence of type 2 diabetes.

        Further research is required to establish causation.
        """
    },

    "extracted_evidence": {
        "relevant_evidence": [
            "Further research is required to establish causation."
        ],
        "missing_information": [
            "Specific study limitations beyond the need for further research",
            "Potential confounding factors considered or not considered",
            "Detailed discussion of causal inference limitations"
        ],
        "evidence_summary": (
            "The abstract notes that further research is required "
            "to establish causation."
        )
    }
}


result = analyze_research_evidence(state)

print("\nCRITICAL ANALYSIS:")
print(result["critical_analysis"])
