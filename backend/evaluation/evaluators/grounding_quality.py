
def evaluate_grounding_quality(
    grounding_result: dict,
    expected: dict
) -> dict:

    actual = grounding_result.get("grounded")

    expected_grounded = expected.get("grounded", True)

    passed = actual is expected_grounded

    return {
        "passed": passed,
        "expected_grounded": expected_grounded,
        "actual_grounded": actual,
        "unsupported_claim_count": len(
            grounding_result.get("unsupported_claims", [])
        ),
        "verification_summary": grounding_result.get(
            "verification_summary", ""
        )
    }
