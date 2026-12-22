
from app.agents.nodes.evidence_extractor import (
    extract_research_evidence
)


state = {
    "question": "What were its limitations?",

    "original_question": "What were its limitations?",

    "resolved_question": (
        "What were the limitations of the study examining "
        "the association between physical activity and type 2 diabetes?"
    ),

    "query_analysis": {
        "is_follow_up": True,
        "question_type": "Study limitations inquiry",
        "research_keywords": [
            "physical activity",
            "type 2 diabetes",
            "study limitations"
        ],
        "information_needed": [
            "Study limitations",
            "Potential confounding factors",
            "Causal inference limitations"
        ]
    },

    "article": {
        "title": "Physical Activity and Type 2 Diabetes",
        "abstract": """
        This study examined the association between physical
        activity and type 2 diabetes.

        Higher physical activity was associated with a lower
        prevalence of type 2 diabetes.

        Further research is required to establish causation.
        """
    }
}

result = extract_research_evidence(state)

print("\nEXTRACTED EVIDENCE:")
print(result["extracted_evidence"])
