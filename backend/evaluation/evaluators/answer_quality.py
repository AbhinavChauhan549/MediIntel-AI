
def evaluate_answer_quality(result: dict) -> dict:

    answer = result.get("research_answer", {})

    answer_text = answer.get("answer", "")
    evidence_basis = answer.get("evidence_basis", "")
    limitations = answer.get("limitations", [])

    checks = {
        "answer_nonempty": (
            isinstance(answer_text, str)
            and bool(answer_text.strip())
        ),
        "evidence_basis_nonempty": (
            isinstance(evidence_basis, str)
            and bool(evidence_basis.strip())
        ),
        "limitations_valid": isinstance(limitations, list),
        "grounding_passed": (
            result.get("grounding_result", {}).get("grounded")
            is True
        ),
        "validation_passed": (
            result.get("errors", []) == []
        )
    }

    return {
        "passed": all(checks.values()),
        "checks": checks
    }
