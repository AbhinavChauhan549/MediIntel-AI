
from app.agents.nodes.grounding_verifier import verify_research_grounding


test_input = {
    "question": "What risk factors are reported?",
    
    "article": {
        "title": "Risk Factors for Type 2 Diabetes",
        "abstract": (
            "Higher body mass index and physical inactivity "
            "were associated with increased risk of Type 2 diabetes."
        )
    },

    "research_answer": {
        "answer": (
            "The study found that smoking increases Type 2 diabetes "
            "risk by 75% and that BMI is associated with diabetes."
        ),

        "evidence_basis": (
            "The study reports a 75% increased risk from smoking."
        ),

        "limitations": []
    }
}


# Call the verifier directly
result = verify_research_grounding(test_input)

grounding = result["grounding_result"]


print("\nGrounding Rejection Test")
print("========================")

print("\nGrounding Result:")
print(grounding)

print("\nGrounded:", grounding["grounded"])
print("Unsupported Claims:", grounding["unsupported_claims"])
print("Correction Guidance:", grounding["correction_guidance"])


assert grounding["grounded"] is False, (
    "Verifier failed to reject unsupported claims."
)

assert len(grounding["unsupported_claims"]) > 0, (
    "Unsupported claims were not identified."
)

print("\nGrounding rejection test passed.")
