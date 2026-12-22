
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.clinical_observation import ClinicalObservation
from app.models.patient import Patient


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


def classify_clinical_value(
    value: float | None,
    reference_range: str | None
) -> str:
    """
    Classify a value using the reference range provided
    by the laboratory report.

    Supported formats:
        12 - 16
        12.0-16.0
        < 200
        <= 200
        > 60
        >= 60

    Returns:
        within_range
        below_range
        above_range
        unknown
    """

    if value is None or not reference_range:
        return "unknown"

    reference_range = reference_range.strip()

    range_match = re.fullmatch(
        r"\s*(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)\s*",
        reference_range
    )

    if range_match:

        lower = float(range_match.group(1))
        upper = float(range_match.group(2))

        if lower > upper:
            return "unknown"

        if value < lower:
            return "below_range"

        if value > upper:
            return "above_range"

        return "within_range"

    limit_match = re.fullmatch(
        r"\s*(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)\s*",
        reference_range
    )

    if limit_match:

        operator = limit_match.group(1)
        limit = float(limit_match.group(2))

        if operator == "<":
            return (
                "within_range"
                if value < limit
                else "above_range"
            )

        if operator == "<=":
            return (
                "within_range"
                if value <= limit
                else "above_range"
            )

        if operator == ">":
            return (
                "within_range"
                if value > limit
                else "below_range"
            )

        if operator == ">=":
            return (
                "within_range"
                if value >= limit
                else "below_range"
            )

    return "unknown"


def interpret_status_change(
    previous_status: str,
    latest_status: str
) -> str:
    """
    Identify changes in reference-range classification.

    Does not determine whether a change is clinically
    beneficial or harmful.
    """

    if "unknown" in (previous_status, latest_status):
        return "insufficient_reference_data"

    if previous_status == latest_status:
        return "unchanged_status"

    if (
        previous_status != "within_range"
        and latest_status == "within_range"
    ):
        return "moved_into_reference_range"

    if (
        previous_status == "within_range"
        and latest_status != "within_range"
    ):
        return "moved_out_of_reference_range"

    return "changed_abnormal_status"


def interpret_clinical_trend(
    previous_status: str,
    latest_status: str,
    status_change: str,
    previous_reference_range: str | None,
    latest_reference_range: str | None,
) -> dict:
    """
    Provide conservative trend interpretation using
    report-specific reference ranges.

    This function does not diagnose or recommend treatment.
    """

    if status_change == "insufficient_reference_data":
        return {
            "category": "insufficient_data",
            "explanation": (
                "Reference-range information is unavailable or "
                "could not be interpreted. A clinical trend cannot "
                "be established."
            ),
        }

    # Check whether laboratory reference ranges changed.
    ranges_differ = (
        (previous_reference_range or "").strip()
        != (latest_reference_range or "").strip()
    )

    if ranges_differ and status_change in (
        "moved_into_reference_range",
        "moved_out_of_reference_range",
    ):
        return {
            "category": "needs_clinical_context",
            "explanation": (
                "The reference ranges differ between reports. "
                "The apparent change in clinical status may be "
                "related to different laboratory reference criteria."
            ),
        }

    if status_change == "moved_into_reference_range":
        return {
            "category": "potentially_favorable",
            "explanation": (
                "The value moved from outside the reference range "
                "to within the reference range. This may represent "
                "a favorable change, but clinical interpretation "
                "requires professional review."
            ),
        }

    if status_change == "moved_out_of_reference_range":
        return {
            "category": "potentially_unfavorable",
            "explanation": (
                "The value moved from within the reference range "
                "to outside the reference range. Clinical follow-up "
                "may be appropriate."
            ),
        }

    if status_change == "unchanged_status":

        if previous_status == "within_range":
            return {
                "category": "within_reference_range",
                "explanation": (
                    "The value was within the laboratory reference "
                    "range in both reports. This does not establish "
                    "that the numerical change is clinically insignificant."
                ),
            }

        return {
            "category": "persistent_abnormality",
            "explanation": (
                "The value remained outside the laboratory reference "
                "range in both reports. Its significance depends on "
                "the patient's clinical context."
            ),
        }

    return {
        "category": "needs_clinical_context",
        "explanation": (
            "The clinical status changed, but the available "
            "reference-range information is insufficient to "
            "determine whether the change is favorable or unfavorable."
        ),
    }


def calculate_age(
    date_of_birth: date | None,
    reference_date: date
) -> int | None:
    """Calculate age on a specific report date."""

    if date_of_birth is None:
        return None

    age = reference_date.year - date_of_birth.year

    if (
        reference_date.month,
        reference_date.day
    ) < (
        date_of_birth.month,
        date_of_birth.day
    ):
        age -= 1

    return age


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

    Includes:
        - Numerical comparison
        - Percentage change
        - Reference-range classification
        - Clinical status-change classification
        - Conservative trend interpretation
        - Patient demographic context
        - Age at both report dates
    """

    # Step 1: Retrieve the patient using ownership validation.

    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.owner_id == owner_id
        )
    )

    if patient is None:
        return {
            "message": "Patient not found.",
            "comparisons": []
        }

    # Step 2: Retrieve the two latest eligible reports.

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

    # Step 3: Retrieve approved observations.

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

    # Step 4: Group observations by normalized test name.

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

    # Step 5: Match observations between reports.

    for test_key, previous_items in previous_grouped.items():

        latest_items = latest_grouped.get(test_key)

        if not latest_items:

            unmatched_tests.append({
                "test_name": previous_items[0].test_name,
                "available_in": "previous_report",
            })

            continue

        if len(previous_items) != 1 or len(latest_items) != 1:

            ambiguous_tests.append({
                "test_name": previous_items[0].test_name,
                "reason": "Multiple observations found for this test.",
            })

            continue

        previous = previous_items[0]
        latest = latest_items[0]

        # Step 6: Check unit compatibility.

        if normalize_unit(previous.unit) != normalize_unit(latest.unit):

            comparisons.append({
                "test_name": previous.test_name,
                "comparison_status": "incompatible_units",
                "previous_unit": previous.unit,
                "latest_unit": latest.unit,
            })

            continue

        # Step 7: Require numeric values.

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

        # Step 8: Calculate numerical changes.

        value_comparison = compare_values(
            previous.numeric_value,
            latest.numeric_value,
        )

        # Step 9: Classify both values using report ranges.

        previous_status = classify_clinical_value(
            previous.numeric_value,
            previous.reference_range
        )

        latest_status = classify_clinical_value(
            latest.numeric_value,
            latest.reference_range
        )

        # Step 10: Interpret status changes.

        status_change = interpret_status_change(
            previous_status,
            latest_status
        )

        # Step 11: Interpret the clinical trend conservatively.

        trend_interpretation = interpret_clinical_trend(
            previous_status=previous_status,
            latest_status=latest_status,
            status_change=status_change,
            previous_reference_range=previous.reference_range,
            latest_reference_range=latest.reference_range,
        )

        # Step 12: Build comparison result.

        comparisons.append({
            "test_name": latest.test_name,
            "unit": latest.unit,
            "comparison_status": "compared",

            **value_comparison,

            "previous_reference_range": previous.reference_range,
            "latest_reference_range": latest.reference_range,

            "previous_clinical_status": previous_status,
            "latest_clinical_status": latest_status,

            "clinical_status_change": status_change,

            "trend_interpretation": trend_interpretation,
        })

    # Step 13: Identify tests newly present in latest report.

    for test_key, latest_items in latest_grouped.items():

        if test_key not in previous_grouped:

            unmatched_tests.append({
                "test_name": latest_items[0].test_name,
                "available_in": "latest_report",
            })

    # Step 14: Return complete comparison response.

    return {
        "patient_id": patient_id,
        "condition_name": condition_name,

        "patient_context": {
            "patient_id": patient.id,
            "sex": patient.sex,

            "age_at_previous_report": calculate_age(
                patient.date_of_birth,
                previous_document.report_date
            ),

            "age_at_latest_report": calculate_age(
                patient.date_of_birth,
                latest_document.report_date
            ),
        },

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
