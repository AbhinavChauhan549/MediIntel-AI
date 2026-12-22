
from app.agents.nodes.answer_corrector import (
    correct_research_answer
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
        "abstract": """
        This study examined the association between physical
        activity and type 2 diabetes.

        Higher physical activity was associated with a lower
        prevalence of type 2 diabetes.

        Further research is required to establish causation.
        """
    },

    "research_answer": {
        "answer": (
            "The study found that physical activity reduced "
            "diabetes risk by 75%. Its association may have "
            "been influenced by age, diet and socioeconomic status."
        ),
        "evidence_basis": (
            "The abstract discusses physical activity and diabetes."
        ),
        "limitations": [
            "Potential confounding factors affected the results."
        ]
    },

    "grounding_result": {
        "grounded": False,
        "unsupported_claims": [
            "Physical activity reduced diabetes risk by 75%.",
            "Age, diet and socioeconomic status influenced the association."
        ],
        "correction_guidance": [
            "Remove the unsupported 75% statistic.",
            "Remove unsupported claims about confounding factors.",
            "Use only findings explicitly reported in the abstract."
        ],
        "verification_summary": (
            "The previous answer contains unsupported claims."
        )
    },

    "correction_attempts": 0
}


result = correct_research_answer(state)

print("\nCORRECTED ANSWER:")
print(result["research_answer"])

print("\nCORRECTION ATTEMPTS:")
print(result["correction_attempts"])
