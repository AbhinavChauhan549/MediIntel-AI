
from evaluation.metrics import calculate_metrics


def test_metrics_calculation():

    results = [
        {
            "passed": True,
            "evidence_quality": {
                "passed": True,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0
            }
        },
        {
            "passed": False,
            "evidence_quality": {
                "passed": True,
                "precision": 1.0,
                "recall": 0.5,
                "f1_score": 0.6667
            }
        },
        {
            "passed": True,
            "evidence_quality": {
                "passed": True,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0
            }
        },
        {
            "passed": False,
            "error": "Daily LLM quota exhausted"
        }
    ]

    metrics = calculate_metrics(results)

    assert metrics["total_cases"] == 4
    assert metrics["completed_cases"] == 3
    assert metrics["execution_errors"] == 1

    assert metrics["overall_passed"] == 2
    assert metrics["overall_failed"] == 1

    assert metrics["evidence_metrics"]["evaluated"] == 3
    assert metrics["evidence_metrics"]["average_precision"] == 1.0
    assert metrics["evidence_metrics"]["average_recall"] == 0.8333
    assert metrics["evidence_metrics"]["average_f1_score"] == 0.8889
