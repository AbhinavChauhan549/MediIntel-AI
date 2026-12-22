
from evaluation.evaluators.evidence_quality import (
    calculate_semantic_evidence_metrics
)


def test_semantic_paraphrase_matching():

    expected = [
        "Higher physical activity was associated with "
        "a lower prevalence of type 2 diabetes."
    ]

    extracted = [
        "People who were more physically active had "
        "a lower prevalence of type 2 diabetes."
    ]

    result = calculate_semantic_evidence_metrics(
        extracted,
        expected,
        threshold=0.80
    )

    assert result["true_positives"] == 1
    assert result["false_positives"] == 0
    assert result["false_negatives"] == 0
    assert result["f1_score"] == 1.0


def test_semantic_duplicate_matching():

    expected = [
        "Higher physical activity was associated with "
        "a lower prevalence of type 2 diabetes."
    ]

    extracted = [
        "Higher physical activity was associated with "
        "a lower prevalence of type 2 diabetes.",
        "People who were more physically active had "
        "a lower prevalence of type 2 diabetes."
    ]

    result = calculate_semantic_evidence_metrics(
        extracted,
        expected,
        threshold=0.80
    )

    assert result["true_positives"] == 1
    assert result["false_positives"] == 1


def test_semantic_empty_evidence():

    result = calculate_semantic_evidence_metrics(
        [],
        []
    )

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0
