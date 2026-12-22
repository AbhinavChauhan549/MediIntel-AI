
from app.agents.nodes.output_validator import (
    validate_research_output
)


valid_state = {
    "question": "What were its limitations?",

    "resolved_question": (
        "What were the limitations of the study?"
    ),

    "research_answer": {
        "answer": "Further research is required to establish causation.",
        "evidence_basis": "The abstract explicitly states this.",
        "limitations": [
            "Further research is required to establish causation."
        ]
    },

    "critical_analysis": {
        "evidence_sufficiency": "partially_sufficient",
        "limitations": [
            "Causality cannot be established from the reported information."
        ],
        "conflicting_evidence": [],
        "analysis": "The abstract provides partial evidence."
    },

    "extracted_evidence": {
        "relevant_evidence": [
            "Further research is required to establish causation."
        ],
        "missing_information": [
            "Study design and sample size."
        ],
        "evidence_summary": "Partial evidence available."
    },

    "grounding_result": {
        "grounded": True,
        "unsupported_claims": [],
        "correction_guidance": [],
        "verification_summary": "All claims are grounded."
    }
}


# TEST 1: Valid output
result = validate_research_output(valid_state)

print("\nTEST 1: VALID OUTPUT")
print(result)

assert result["errors"] == []


# TEST 2: Ungrounded output
invalid_state = valid_state.copy()

invalid_state["grounding_result"] = {
    "grounded": False,
    "unsupported_claims": ["Unsupported claim"],
    "correction_guidance": ["Remove unsupported claim"],
    "verification_summary": "Verification failed."
}

result = validate_research_output(invalid_state)

print("\nTEST 2: UNGROUNDED OUTPUT")
print(result)

assert len(result["errors"]) > 0


# TEST 3: Invalid evidence sufficiency
invalid_state = valid_state.copy()

invalid_state["critical_analysis"] = {
    **valid_state["critical_analysis"],
    "evidence_sufficiency": "unknown"
}

result = validate_research_output(invalid_state)

print("\nTEST 3: INVALID EVIDENCE SUFFICIENCY")
print(result)

assert len(result["errors"]) > 0


# TEST 4: Missing evidence
invalid_state = valid_state.copy()
invalid_state["extracted_evidence"] = None

result = validate_research_output(invalid_state)

print("\nTEST 4: MISSING EVIDENCE")
print(result)

assert len(result["errors"]) > 0


print("\nALL OUTPUT VALIDATOR TESTS PASSED")
