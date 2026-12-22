
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.clinical_observation import ClinicalObservation


def normalize_test_name(test_name: str) -> str:
    """Normalize test names for matching."""
    return " ".join(test_name.lower().strip().split())


def normalize_unit(unit: str | None) -> str:
    """Normalize units without performing unsafe conversions."""
    return (unit or "").strip().lower()


def compare_values(previous_value: float, latest_value: float) -> dict:
    """Calculate numerical changes without assigning clinical meaning."""

    difference = latest_value - previous_value

    percentage_change = None

    if previous_value != 0:
        percentage_change = round(
            (difference / abs(previous_value)) * 100,
            2
        )

    if difference > 0:
        direction = "increased"
    elif difference < 0:
        direction = "decreased"
    else:
        direction = "unchanged"

    return {
        "previous_value": previous_value,
        "latest_value": latest_value,
        "difference": round(difference, 4),
        "percentage_change": percentage_change,
        "direction": direction,
    }


def compare_clinical_reports(
    db: Session,
    patient_id: int,
    owner_id: int,
    condition_name: str,
) -> dict:
    """
    Compare the two most recent completed clinical reports
    for a patient and condition.

    Only approved observations are considered.
    """

    # Step 1: Retrieve the two latest eligible reports.
    documents = db.scalars(
        select(Document)
        .where(
            Document.patient_id == patient_id,
            Document.owner_id == owner_id,
            Document.condition_name.ilike(condition_name.strip()),
            Document.report_date.is_not(None),
            Document.clinical_extraction_status == "completed",
        )
        .order_by(
            Document.report_date.desc(),
            Document.id.desc()
        )
        .limit(2)
    ).all()

    if len(documents) < 2:
        return {
            "message": "At least two completed reports are required.",
            "reports_found": len(documents),
            "comparisons": [],
        }

    latest_document = documents[0]
    previous_document = documents[1]

    # Step 2: Retrieve approved observations from both reports.
    previous_observations = db.scalars(
        select(ClinicalObservation)
        .where(
            ClinicalObservation.document_id == previous_document.id,
            ClinicalObservation.review_status == "approved",
        )
    ).all()

    latest_observations = db.scalars(
        select(ClinicalObservation)
        .where(
            ClinicalObservation.document_id == latest_document.id,
            ClinicalObservation.review_status == "approved",
        )
    ).all()

    # Step 3: Group observations by normalized test name.
    previous_grouped = {}

    for observation in previous_observations:
        key = normalize_test_name(observation.test_name)
        previous_grouped.setdefault(key, []).append(observation)

    latest_grouped = {}

    for observation in latest_observations:
        key = normalize_test_name(observation.test_name)
        latest_grouped.setdefault(key, []).append(observation)

    comparisons = []
    unmatched_tests = []
    ambiguous_tests = []

    # Step 4: Match observations between reports.
    for test_key, previous_items in previous_grouped.items():

        latest_items = latest_grouped.get(test_key)

        if not latest_items:
            unmatched_tests.append({
                "test_name": previous_items[0].test_name,
                "available_in": "previous_report",
            })
            continue

        # Avoid guessing when a report contains duplicate test entries.
        if len(previous_items) != 1 or len(latest_items) != 1:
            ambiguous_tests.append({
                "test_name": previous_items[0].test_name,
                "reason": "Multiple observations found for this test.",
            })
            continue

        previous = previous_items[0]
        latest = latest_items[0]

        # Step 5: Do not compare incompatible units.
        if normalize_unit(previous.unit) != normalize_unit(latest.unit):
            comparisons.append({
                "test_name": previous.test_name,
                "comparison_status": "incompatible_units",
                "previous_unit": previous.unit,
                "latest_unit": latest.unit,
            })
            continue

        # Step 6: Require numeric values for numerical comparison.
        if (
            previous.numeric_value is None
            or latest.numeric_value is None
        ):
            comparisons.append({
                "test_name": previous.test_name,
                "comparison_status": "non_numeric",
                "previous_value": previous.value_text,
                "latest_value": latest.value_text,
                "unit": latest.unit,
            })
            continue

        value_comparison = compare_values(
            previous.numeric_value,
            latest.numeric_value,
        )

        comparisons.append({
            "test_name": latest.test_name,
            "unit": latest.unit,
            "comparison_status": "compared",
            **value_comparison,
            "previous_reference_range": previous.reference_range,
            "latest_reference_range": latest.reference_range,
        })

    # Step 7: Identify tests newly present in the latest report.
    for test_key, latest_items in latest_grouped.items():

        if test_key not in previous_grouped:
            unmatched_tests.append({
                "test_name": latest_items[0].test_name,
                "available_in": "latest_report",
            })

    return {
        "patient_id": patient_id,
        "condition_name": condition_name,
        "previous_report": {
            "document_id": previous_document.id,
            "report_date": previous_document.report_date,
        },
        "latest_report": {
            "document_id": latest_document.id,
            "report_date": latest_document.report_date,
        },
        "approved_observations": {
            "previous": len(previous_observations),
            "latest": len(latest_observations),
        },
        "comparisons": comparisons,
        "unmatched_tests": unmatched_tests,
        "ambiguous_tests": ambiguous_tests,
    }
