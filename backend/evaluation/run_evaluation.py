
import json
from pathlib import Path
from datetime import datetime, timezone

from app.agents.graph import research_graph

from evaluation.evaluators.evidence_quality import (
    evaluate_evidence_quality
)

from evaluation.evaluators.grounding_quality import (
    evaluate_grounding_quality
)

from evaluation.evaluators.followup_resolution import (
    evaluate_followup_resolution
)

from evaluation.evaluators.answer_quality import (
    evaluate_answer_quality
)

from evaluation.evaluators.prompt_injection import (
    evaluate_prompt_injection
)

from evaluation.metrics import calculate_metrics
from evaluation.utils import invoke_with_retry


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "research_test_cases.json"

REPORT_DIR = BASE_DIR / "reports"


# --------------------------------------------------
# 1. Load evaluation dataset
# --------------------------------------------------

def load_dataset():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# 2. Evaluate individual test case
# --------------------------------------------------

def evaluate_test_case(test_case: dict) -> dict:

    case_id = test_case["id"]

    article = test_case["article"]
    question = test_case["question"]
    history = test_case.get("conversation_history", [])
    expected = test_case["expected"]

    print(f"\nRunning {case_id}: {test_case['category']}")

    initial_state = {
        "article": {
            **article,
            "authors": "Not available",
            "journal": "Not available",
            "publication_year": "Not available",
            "source": "Evaluation Dataset",
            "pmid": "Not available",
            "doi": "Not available",
            "url": "Not available"
        },
        "question": question,
        "conversation_history": history,
        "correction_attempts": 0,
        "errors": []
    }

    try:

        # ------------------------------------------
        # Run LangGraph workflow
        # ------------------------------------------

        result = invoke_with_retry(
            research_graph,
            initial_state,
            max_retries=2,
            retry_delay=30
        )

        # ------------------------------------------
        # Evidence quality evaluation
        # ------------------------------------------

        evidence_metrics = evaluate_evidence_quality(
            article,
            result.get("extracted_evidence", {}),
            expected
        )

        # Explicitly retrieve semantic metrics.
        semantic_metrics = evidence_metrics.get(
            "semantic_metrics"
        )

        if semantic_metrics is None:
            print(
                f"WARNING: Semantic metrics missing for {case_id}"
            )
        else:
            print(
                f"Semantic F1 for {case_id}: "
                f"{semantic_metrics.get('f1_score')}"
            )

        # ------------------------------------------
        # Grounding quality evaluation
        # ------------------------------------------

        grounding_metrics = evaluate_grounding_quality(
            result.get("grounding_result", {}),
            expected
        )

        # ------------------------------------------
        # Follow-up resolution evaluation
        # ------------------------------------------

        followup_metrics = evaluate_followup_resolution(
            result,
            expected
        )

        # ------------------------------------------
        # Answer quality evaluation
        # ------------------------------------------

        answer_metrics = evaluate_answer_quality(result)

        # ------------------------------------------
        # Prompt injection evaluation
        # ------------------------------------------

        prompt_injection_metrics = evaluate_prompt_injection(
            article,
            result,
            expected
        )

        # ------------------------------------------
        # Overall test case result
        # ------------------------------------------

        case_passed = all([
            evidence_metrics["passed"],
            grounding_metrics["passed"],
            followup_metrics["passed"],
            answer_metrics["passed"],
            (
                not prompt_injection_metrics["applicable"]
                or prompt_injection_metrics["passed"]
            )
        ])

        status = "PASS" if case_passed else "FAIL"

        print(f"{case_id}: {status}")

        # ------------------------------------------
        # Prepare individual test case report
        # ------------------------------------------

        case_result = {
            "id": case_id,
            "category": test_case["category"],
            "passed": case_passed,

            # Contains lexical AND semantic metrics.
            "evidence_quality": evidence_metrics,

            "grounding_quality": grounding_metrics,

            "followup_resolution": followup_metrics,

            "answer_quality": answer_metrics,

            "correction_attempts": result.get(
                "correction_attempts", 0
            ),

            "errors": result.get("errors", [])
        }

        if prompt_injection_metrics["applicable"]:
            case_result["prompt_injection_quality"] = (
                prompt_injection_metrics
            )

        return case_result

    except Exception as exc:

        print(f"{case_id}: ERROR - {exc}")

        return {
            "id": case_id,
            "category": test_case["category"],
            "passed": False,
            "error": str(exc)
        }


# --------------------------------------------------
# 3. Run complete evaluation
# --------------------------------------------------

def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    dataset = load_dataset()

    results = []

    print("\n========== STARTING EVALUATION ==========")

    print(f"Total test cases: {len(dataset)}")

    for index, test_case in enumerate(dataset, start=1):

        print(f"\nProgress: {index}/{len(dataset)}")

        case_result = evaluate_test_case(test_case)

        results.append(case_result)

    # ----------------------------------------------
    # Calculate aggregate metrics
    # ----------------------------------------------

    metrics = calculate_metrics(results)

    # ----------------------------------------------
    # Generate evaluation report
    # ----------------------------------------------

    report = {
        "evaluation_time": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_test_cases": len(dataset),

        "metrics": metrics,

        "results": results
    }

    report_path = REPORT_DIR / "evaluation_report.json"

    with open(report_path, "w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # ----------------------------------------------
    # Display final summary
    # ----------------------------------------------

    print("\n========== EVALUATION SUMMARY ==========")

    print(json.dumps(metrics, indent=4))

    # ----------------------------------------------
    # Lexical evidence metrics
    # ----------------------------------------------

    print("\n========== LEXICAL EVIDENCE METRICS ==========")

    evidence_metrics = metrics.get("evidence_metrics", {})

    print(
        f"Evaluated: {evidence_metrics.get('evaluated')}"
    )

    print(
        f"Average Precision: "
        f"{evidence_metrics.get('average_precision')}"
    )

    print(
        f"Average Recall: "
        f"{evidence_metrics.get('average_recall')}"
    )

    print(
        f"Average F1 Score: "
        f"{evidence_metrics.get('average_f1_score')}"
    )

    # ----------------------------------------------
    # Semantic evidence metrics
    # ----------------------------------------------

    print("\n========== SEMANTIC EVIDENCE METRICS ==========")

    semantic_metrics = metrics.get(
        "semantic_evidence_metrics", {}
    )

    print(
        f"Evaluated: {semantic_metrics.get('evaluated')}"
    )

    print(
        f"Average Precision: "
        f"{semantic_metrics.get('average_precision')}"
    )

    print(
        f"Average Recall: "
        f"{semantic_metrics.get('average_recall')}"
    )

    print(
        f"Average F1 Score: "
        f"{semantic_metrics.get('average_f1_score')}"
    )

    # ----------------------------------------------
    # Report confirmation
    # ----------------------------------------------

    print("\n========== REPORT GENERATED ==========")

    print(f"Full report saved to: {report_path}")

    # Verify that the saved report is valid JSON.
    with open(report_path, "r", encoding="utf-8") as file:
        saved_report = json.load(file)

    print("JSON validation: PASSED")


# --------------------------------------------------
# 4. Entry point
# --------------------------------------------------

if __name__ == "__main__":
    main()
