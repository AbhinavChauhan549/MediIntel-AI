
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END


MAX_CORRECTION_ATTEMPTS = 1


class TestState(TypedDict, total=False):
    research_answer: dict[str, Any]
    grounding_result: dict[str, Any]
    correction_attempts: int
    verification_count: int
    errors: list[str]


def create_test_graph(should_pass_after_correction: bool):

    def generate_initial_answer(state: TestState) -> dict:
        return {
            "research_answer": {
                "answer": "Smoking increases diabetes risk by 75%.",
                "evidence_basis": "Unsupported smoking statistic.",
                "limitations": []
            },
            "correction_attempts": 0,
            "verification_count": 0
        }

    def mock_grounding_verifier(state: TestState) -> dict:

        verification_count = state.get("verification_count", 0) + 1

        # First verification always rejects the answer.
        if verification_count == 1:
            grounded = False

        # Second verification depends on the test scenario.
        else:
            grounded = should_pass_after_correction

        if grounded:
            grounding_result = {
                "grounded": True,
                "unsupported_claims": [],
                "correction_guidance": [],
                "verification_summary": "Answer is grounded."
            }
        else:
            grounding_result = {
                "grounded": False,
                "unsupported_claims": [
                    "Smoking increases diabetes risk by 75%."
                ],
                "correction_guidance": [
                    "Remove unsupported smoking statistics."
                ],
                "verification_summary": "Unsupported claim detected."
            }

        return {
            "grounding_result": grounding_result,
            "verification_count": verification_count
        }

    def mock_answer_corrector(state: TestState) -> dict:

        return {
            "research_answer": {
                "answer": (
                    "Higher BMI and physical inactivity are "
                    "associated with increased risk of Type 2 diabetes."
                ),
                "evidence_basis": (
                    "The abstract reports an association with "
                    "higher BMI and physical inactivity."
                ),
                "limitations": [
                    "The abstract does not establish causality."
                ]
            },
            "correction_attempts": (
                state.get("correction_attempts", 0) + 1
            )
        }

    def route_after_grounding(state: TestState) -> str:

        grounding = state.get("grounding_result", {})

        if grounding.get("grounded") is True:
            return "success"

        attempts = state.get("correction_attempts", 0)

        if attempts < MAX_CORRECTION_ATTEMPTS:
            return "retry"

        return "failed"

    workflow = StateGraph(TestState)

    workflow.add_node(
        "generate_answer",
        generate_initial_answer
    )

    workflow.add_node(
        "verify_answer",
        mock_grounding_verifier
    )

    workflow.add_node(
        "correct_answer",
        mock_answer_corrector
    )

    workflow.add_edge(
        START,
        "generate_answer"
    )

    workflow.add_edge(
        "generate_answer",
        "verify_answer"
    )

    workflow.add_conditional_edges(
        "verify_answer",
        route_after_grounding,
        {
            "success": END,
            "retry": "correct_answer",
            "failed": END
        }
    )

    workflow.add_edge(
        "correct_answer",
        "verify_answer"
    )

    return workflow.compile()


# --------------------------------------------------
# TEST CASE 1: Correction succeeds
# --------------------------------------------------

print("\nTEST CASE 1: CORRECTION SUCCEEDS")
print("================================")

success_graph = create_test_graph(
    should_pass_after_correction=True
)

success_result = success_graph.invoke({})

print("Grounding:", success_result["grounding_result"])
print("Correction attempts:", success_result["correction_attempts"])
print("Verification count:", success_result["verification_count"])

assert success_result["grounding_result"]["grounded"] is True
assert success_result["correction_attempts"] == 1
assert success_result["verification_count"] == 2

print("TEST CASE 1 PASSED")


# --------------------------------------------------
# TEST CASE 2: Correction still fails
# --------------------------------------------------

print("\nTEST CASE 2: CORRECTION STILL FAILS")
print("==================================")

failure_graph = create_test_graph(
    should_pass_after_correction=False
)

failure_result = failure_graph.invoke({})

print("Grounding:", failure_result["grounding_result"])
print("Correction attempts:", failure_result["correction_attempts"])
print("Verification count:", failure_result["verification_count"])

assert failure_result["grounding_result"]["grounded"] is False
assert failure_result["correction_attempts"] == 1
assert failure_result["verification_count"] == 2

print("TEST CASE 2 PASSED")


print("\nALL RETRY-ROUTING TESTS PASSED")
