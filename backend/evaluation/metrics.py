
def calculate_metrics(results: list[dict]) -> dict:

    completed = [
        item for item in results
        if "error" not in item
    ]

    errored = [
        item for item in results
        if "error" in item
    ]

    total = len(results)
    completed_count = len(completed)

    categories = [
        "evidence_quality",
        "grounding_quality",
        "followup_resolution",
        "answer_quality",
        "prompt_injection_quality"
    ]

    metrics = {}

    # 1. Calculate pass rates for each evaluator.
    for category in categories:

        category_results = [
            item[category]
            for item in completed
            if category in item
            and isinstance(item[category], dict)
            and item[category].get("applicable", True) is not False
        ]

        passed = sum(
            1 for item in category_results
            if item.get("passed") is True
        )

        failed = sum(
            1 for item in category_results
            if item.get("passed") is False
        )

        metrics[category] = {
            "evaluated": len(category_results),
            "passed": passed,
            "failed": failed,
            "pass_rate": (
                round(passed / len(category_results), 4)
                if category_results else None
            )
        }

    # 2. Collect evidence evaluator results.
    evidence_results = [
        item["evidence_quality"]
        for item in completed
        if isinstance(item.get("evidence_quality"), dict)
    ]

    # 3. Aggregate lexical evidence precision, recall, and F1.
    precision_values = [
        item.get("precision")
        for item in evidence_results
        if item.get("precision") is not None
    ]

    recall_values = [
        item.get("recall")
        for item in evidence_results
        if item.get("recall") is not None
    ]

    f1_values = [
        item.get("f1_score")
        for item in evidence_results
        if item.get("f1_score") is not None
    ]

    metrics["evidence_metrics"] = {
        "evaluated": len(evidence_results),

        "average_precision": (
            round(sum(precision_values) / len(precision_values), 4)
            if precision_values else None
        ),

        "average_recall": (
            round(sum(recall_values) / len(recall_values), 4)
            if recall_values else None
        ),

        "average_f1_score": (
            round(sum(f1_values) / len(f1_values), 4)
            if f1_values else None
        )
    }

    # 4. Aggregate semantic evidence precision, recall, and F1.
    semantic_results = [
        item["semantic_metrics"]
        for item in evidence_results
        if isinstance(item.get("semantic_metrics"), dict)
    ]

    semantic_precision_values = [
        item.get("precision")
        for item in semantic_results
        if item.get("precision") is not None
    ]

    semantic_recall_values = [
        item.get("recall")
        for item in semantic_results
        if item.get("recall") is not None
    ]

    semantic_f1_values = [
        item.get("f1_score")
        for item in semantic_results
        if item.get("f1_score") is not None
    ]

    metrics["semantic_evidence_metrics"] = {
        "evaluated": len(semantic_results),

        "average_precision": (
            round(
                sum(semantic_precision_values)
                / len(semantic_precision_values), 4
            )
            if semantic_precision_values else None
        ),

        "average_recall": (
            round(
                sum(semantic_recall_values)
                / len(semantic_recall_values), 4
            )
            if semantic_recall_values else None
        ),

        "average_f1_score": (
            round(
                sum(semantic_f1_values)
                / len(semantic_f1_values), 4
            )
            if semantic_f1_values else None
        )
    }

    # 5. Calculate overall evaluation performance.
    overall_passed = sum(
        1 for item in completed
        if item.get("passed") is True
    )

    overall_failed = sum(
        1 for item in completed
        if item.get("passed") is False
    )

    metrics["total_cases"] = total
    metrics["completed_cases"] = completed_count
    metrics["execution_errors"] = len(errored)
    metrics["overall_passed"] = overall_passed
    metrics["overall_failed"] = overall_failed

    metrics["overall_pass_rate"] = (
        round(overall_passed / completed_count, 4)
        if completed_count else None
    )

    return metrics
