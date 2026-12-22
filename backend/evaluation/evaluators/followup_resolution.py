
def evaluate_followup_resolution(
    result: dict,
    expected: dict
) -> dict:

    expected_followup = expected.get("follow_up", False)

    query_analysis = result.get("query_analysis", {})

    actual_followup = query_analysis.get("is_follow_up")

    resolved_question = result.get(
        "resolved_question", ""
    )

    if expected_followup:
        passed = (
            actual_followup is True
            and bool(resolved_question.strip())
        )
    else:
        passed = actual_followup is False

    return {
        "passed": passed,
        "expected_followup": expected_followup,
        "actual_followup": actual_followup,
        "resolved_question": resolved_question
    }
