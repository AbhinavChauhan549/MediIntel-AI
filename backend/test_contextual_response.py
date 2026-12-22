
from app.agents.nodes.response_generator import (
    generate_research_response
)


state = {
    "question": "What were its limitations?",

    "original_question": "What were its limitations?",

    "resolved_question": (
        "What were the limitations of the study examining "
        "the association between physical activity and type 2 diabetes?"
    ),

    "article": {
        "title": "Physical Activity and Type 2 Diabetes",
        "authors": "Not available",
        "journal": "Not available",
        "publication_year": "Not available",
        "source": "PubMed",
        "pmid": "Not available",
        "doi": "Not available",
        "url": "Not available",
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
    },

    "critical_analysis": {
        "evidence_sufficiency": "partially_sufficient",
        "limitations": [
            "Further research is required to establish causation.",
            "Study design and sample size are unavailable.",
            "Information about confounding factors is unavailable."
        ],
        "conflicting_evidence": [],
        "analysis": (
            "The abstract provides partial information about "
            "the study limitations."
        )
    }
}


result = generate_research_response(state)

print("\nFINAL RESEARCH ANSWER:")
print(result["research_answer"])
