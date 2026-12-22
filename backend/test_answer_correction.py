
from app.agents.nodes.answer_corrector import correct_research_answer
from app.agents.nodes.grounding_verifier import verify_research_grounding


test_input = {
    "question": "What are the risk factors for Type 2 diabetes?",

    "article": {
        "title": "Risk Factors for Type 2 Diabetes",
        "abstract": (
            "Higher body mass index and physical inactivity "
            "were associated with increased risk of Type 2 diabetes."
        )
    },

    "research_answer": {
        "answer": (
            "Smoking increases Type 2 diabetes risk by 75%. "
            "Higher BMI is also associated with diabetes."
        ),
        "evidence_basis": (
            "The study reports a 75% increased risk from smoking."
        ),
        "limitations": []
    },

    "grounding_result": {
        "grounded": False,
        "unsupported_claims": [
            "Smoking increases Type 2 diabetes risk by 75%."
        ],
        "correction_guidance": [
            "Remove the unsupported smoking claim and its 75% statistic.",
            "Retain only findings supported by the abstract."
        ],
        "verification_summary": (
            "The abstract does not mention smoking or a 75% risk estimate."
        )
    },

    "correction_attempts": 0
}


print("\nANSWER CORRECTION TEST")
print("======================")

# Step 1: Correct unsupported answer
correction_result = correct_research_answer(test_input)

print("\nCorrected Answer:")
print(correction_result["research_answer"])

print("\nCorrection Attempts:")
print(correction_result["correction_attempts"])

# Step 2: Verify corrected answer
verification_input = {
    **test_input,
    **correction_result
}

verification_result = verify_research_grounding(
    verification_input
)

print("\nGrounding Verification:")
print(verification_result["grounding_result"])

# Step 3: Assertions
assert correction_result["correction_attempts"] == 1

assert verification_result["grounding_result"]["grounded"] is True, (
    "Corrected answer did not pass grounding verification."
)

print("\nAnswer correction test passed.")
