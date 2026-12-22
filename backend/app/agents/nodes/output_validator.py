
from app.agents.state import ResearchState


def validate_research_output(
    state: ResearchState
) -> dict:

    errors = []

    # 1. Validate the contextual research question
    question = (
        state.get("resolved_question")
        or state.get("question", "")
    )

    if not isinstance(question, str) or not question.strip():
        errors.append("Research question is missing.")

    # 2. Validate generated research answer
    answer = state.get("research_answer")

    if not isinstance(answer, dict):
        errors.append("Research answer is missing.")

    else:
        if not isinstance(answer.get("answer"), str):
            errors.append("Final answer must be a string.")

        elif not answer["answer"].strip():
            errors.append("Final answer is empty.")

        if not isinstance(answer.get("evidence_basis"), str):
            errors.append("Evidence basis must be a string.")

        elif not answer["evidence_basis"].strip():
            errors.append("Evidence basis is missing.")

        limitations = answer.get("limitations")

        if not isinstance(limitations, list):
            errors.append("Limitations must be a list.")

        elif not all(
            isinstance(item, str) and item.strip()
            for item in limitations
        ):
            errors.append(
                "Every limitation must be a non-empty string."
            )

    # 3. Validate critical analysis
    analysis = state.get("critical_analysis")

    valid_sufficiency = {
        "sufficient",
        "partially_sufficient",
        "insufficient"
    }

    if not isinstance(analysis, dict):
        errors.append("Critical analysis is missing.")

    else:
        if analysis.get("evidence_sufficiency") not in valid_sufficiency:
            errors.append(
                "Invalid evidence sufficiency classification."
            )

        if not isinstance(analysis.get("limitations"), list):
            errors.append(
                "Critical analysis limitations must be a list."
            )

        if not isinstance(analysis.get("conflicting_evidence"), list):
            errors.append(
                "Conflicting evidence must be a list."
            )

        if not isinstance(analysis.get("analysis"), str):
            errors.append(
                "Critical analysis summary must be a string."
            )

    # 4. Validate extracted evidence
    evidence = state.get("extracted_evidence")

    if not isinstance(evidence, dict):
        errors.append("Extracted evidence is missing.")

    else:
        if not isinstance(evidence.get("relevant_evidence"), list):
            errors.append("Invalid relevant evidence.")

        if not isinstance(evidence.get("missing_information"), list):
            errors.append("Invalid missing information.")

        if not isinstance(evidence.get("evidence_summary"), str):
            errors.append("Invalid evidence summary.")

    # 5. Validate grounding verification
    grounding = state.get("grounding_result")

    if not isinstance(grounding, dict):
        errors.append("Grounding verification result is missing.")

    elif grounding.get("grounded") is not True:
        errors.append(
            "Research answer has not passed grounding verification."
        )

    # 6. Return validation results
    return {
        "errors": errors
    }
