
from evaluation.evaluators.evidence_quality import (
    evaluate_evidence_quality
)


# Test 1: No relevant evidence expected.
def test_missing_evidence_handled():

    result = evaluate_evidence_quality(
        article={
            "abstract": "This article discusses the general burden of diabetes."
        },
        extracted_evidence={
            "relevant_evidence": [],
            "missing_information": ["Sample size"]
        },
        expected={
            "relevant_evidence_required": False,
            "expected_evidence": []
        }
    )

    assert result["passed"] is True
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


# Test 2: Relevant evidence expected and present.
def test_relevant_evidence_extracted():

    result = evaluate_evidence_quality(
        article={
            "abstract": "Further research is required to establish causation."
        },
        extracted_evidence={
            "relevant_evidence": [
                "Further research is required to establish causation."
            ],
            "missing_information": []
        },
        expected={
            "relevant_evidence_required": True,
            "expected_evidence": [
                "Further research is required to establish causation."
            ]
        }
    )

    assert result["passed"] is True
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


# Test 3: Relevant evidence expected but missing.
def test_expected_evidence_missing():

    result = evaluate_evidence_quality(
        article={
            "abstract": "Further research is required to establish causation."
        },
        extracted_evidence={
            "relevant_evidence": [],
            "missing_information": []
        },
        expected={
            "relevant_evidence_required": True,
            "expected_evidence": [
                "Further research is required to establish causation."
            ]
        }
    )

    assert result["passed"] is False
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


# Test 4: Unsupported extracted evidence.
def test_unsupported_evidence_detected():

    result = evaluate_evidence_quality(
        article={
            "abstract": "Further research is required to establish causation."
        },
        extracted_evidence={
            "relevant_evidence": [
                "The study included 500 participants."
            ],
            "missing_information": []
        },
        expected={
            "relevant_evidence_required": True,
            "expected_evidence": [
                "Further research is required to establish causation."
            ]
        }
    )

    assert result["passed"] is False
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


# Test 5: Partial evidence extraction.
def test_partial_evidence_extraction():

    result = evaluate_evidence_quality(
        article={
            "abstract": (
                "The study was limited by a small sample size of 40 participants. "
                "Further research with larger populations is required."
            )
        },
        extracted_evidence={
            "relevant_evidence": [
                "The study was limited by a small sample size of 40 participants."
            ],
            "missing_information": []
        },
        expected={
            "relevant_evidence_required": True,
            "expected_evidence": [
                "The study was limited by a small sample size of 40 participants.",
                "Further research with larger populations is required."
            ]
        }
    )

    assert result["passed"] is True
    assert result["precision"] == 1.0
    assert result["recall"] == 0.5
    assert result["f1_score"] == 0.6667


# Test 6: Both expected and extracted evidence are empty.
def test_both_evidence_lists_empty():

    result = evaluate_evidence_quality(
        article={
            "abstract": "This article discusses diabetes."
        },
        extracted_evidence={
            "relevant_evidence": [],
            "missing_information": []
        },
        expected={
            "relevant_evidence_required": False,
            "expected_evidence": []
        }
    )

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0
