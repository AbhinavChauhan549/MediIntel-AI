
from app.agents.nodes.grounding_verifier import (
    verify_research_grounding
)


abstract = """
This study examined the association between physical
activity and type 2 diabetes.

Higher physical activity was associated with a lower
prevalence of type 2 diabetes.

Further research is required to establish causation.
"""


def build_state(answer, evidence_basis, limitations):

    return {
        "question": "What were its limitations?",

        "resolved_question": (
            "What were the limitations of the study examining "
            "the association between physical activity and type 2 diabetes?"
        ),

        "article": {
            "title": "Physical Activity and Type 2 Diabetes",
            "abstract": abstract
        },

        "research_answer": {
            "answer": answer,
            "evidence_basis": evidence_basis,
            "limitations": limitations
        }
    }


# TEST 1: Grounded answer
valid_state = build_state(
    answer=(
        "The abstract states that further research is required "
        "to establish causation."
    ),
    evidence_basis=(
        "The abstract reports an association between higher "
        "physical activity and lower diabetes prevalence."
    ),
    limitations=[
        "Further research is required to establish causation.",
        "Study design and sample size are not reported in the abstract."
    ]
)

valid_result = verify_research_grounding(valid_state)

print("\nTEST 1: VALID ANSWER")
print(valid_result["grounding_result"])


# TEST 2: Fabricated statistic
invalid_state = build_state(
    answer=(
        "Physical activity reduced diabetes risk by 75%."
    ),
    evidence_basis=(
        "The abstract reports a 75% reduction in diabetes risk."
    ),
    limitations=[
        "Further research is required to establish causation."
    ]
)

invalid_result = verify_research_grounding(invalid_state)

print("\nTEST 2: FABRICATED STATISTIC")
print(invalid_result["grounding_result"])


# TEST 3: Unsupported claim inside limitations
invalid_limitation_state = build_state(
    answer=(
        "The abstract reports an association between physical "
        "activity and diabetes."
    ),
    evidence_basis=(
        "Higher physical activity was associated with a lower "
        "prevalence of type 2 diabetes."
    ),
    limitations=[
        "The study failed to control for age and diet."
    ]
)

limitation_result = verify_research_grounding(
    invalid_limitation_state
)

print("\nTEST 3: UNSUPPORTED LIMITATION")
print(limitation_result["grounding_result"])
