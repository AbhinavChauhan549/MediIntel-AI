
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.clinical_observation import ClinicalObservation
from app.models.patient import Patient


# ---------------------------------------------------------
# STEP 1: NORMALIZATION
# ---------------------------------------------------------

def normalize_test_name(test_name: str) -> str:
    """Normalize test names for matching."""
    return " ".join((test_name or "").lower().strip().split())


def normalize_unit(unit: str | None) -> str:
    """
    Normalize units without performing unsafe conversions.

    Unit conversion is intentionally not performed because
    different laboratory methods may use different conventions.
    """
    return (unit or "").strip().lower()


# ---------------------------------------------------------
# STEP 2: NUMERICAL COMPARISON
# ---------------------------------------------------------

def compare_values(
    previous_value: float,
    latest_value: float
) -> dict:
    """
    Calculate numerical changes without assigning clinical meaning.
    """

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


# ---------------------------------------------------------
# STEP 3: REFERENCE RANGE PARSING
# ---------------------------------------------------------

def classify_clinical_value(
    value: float | None,
    reference_range: str | None
) -> str:
    """
    Classify a laboratory value using the reference range
    supplied by the laboratory report.

    Supported formats:
        12 - 16
        12.0-16.0
        12 to 16
        < 200
        <= 200
        > 60
        >= 60

    Returns:
        within_range
        below_range
        above_range
        at_threshold
        unknown

    This function does not determine diagnosis or clinical risk.
    """

    if value is None or not reference_range:
        return "unknown"

    reference_range = reference_range.strip()

    if not reference_range:
        return "unknown"

    # Range format: 12 - 16 or 12 to 16
    range_match = re.fullmatch(
        r"\s*(-?\d+(?:\.\d+)?)\s*(?:[-–]|to)\s*"
        r"(-?\d+(?:\.\d+)?)\s*",
        reference_range,
        flags=re.IGNORECASE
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

    # Threshold format: < 200, <= 200, > 60, >= 60
    limit_match = re.fullmatch(
        r"\s*(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)\s*",
        reference_range
    )

    if limit_match:

        operator = limit_match.group(1)
        limit = float(limit_match.group(2))

        if operator == "<":
            return "within_range" if value < limit else "above_range"

        if operator == "<=":
            return "within_range" if value <= limit else "above_range"

        if operator == ">":
            return "within_range" if value > limit else "below_range"

        if operator == ">=":
            return "within_range" if value >= limit else "below_range"

    return "unknown"


# ---------------------------------------------------------
# STEP 4: REFERENCE STATUS CHANGE
# ---------------------------------------------------------

def interpret_status_change(
    previous_status: str,
    latest_status: str
) -> str:
    """
    Identify changes in laboratory reference-range status.

    This function describes reference-range movement only.
    It does not determine whether the patient has improved
    or deteriorated clinically.
    """

    uncertain_statuses = {
        "unknown",
        "at_threshold"
    }

    if (
        previous_status in uncertain_statuses
        or latest_status in uncertain_statuses
    ):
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


# ---------------------------------------------------------
# STEP 5: CONSERVATIVE CLINICAL TREND INTERPRETATION
# ---------------------------------------------------------

def interpret_clinical_trend(
    previous_status: str,
    latest_status: str,
    status_change: str,
    previous_reference_range: str | None,
    latest_reference_range: str | None,
) -> dict:
    """
    Provide conservative reference-range-based interpretation.

    Important:
    - Does not diagnose disease.
    - Does not prescribe treatment.
    - Does not infer clinical improvement from numerical direction.
    - Does not assume every laboratory parameter has the same
      clinical directionality.
    """

    if status_change == "insufficient_reference_data":

        return {
            "category": "insufficient_data",
            "explanation": (
                "Reference-range information is missing, "
                "unrecognized, or at a threshold boundary. "
                "A reliable clinical trend cannot be established."
            ),
            "interpretation_basis": "reference_range_only",
        }

    # Check whether laboratory reference ranges changed.
    ranges_differ = (
        (previous_reference_range or "").strip()
        != (latest_reference_range or "").strip()
    )

    # Different reference ranges can produce misleading
    # comparisons between reports.
    if ranges_differ:

        return {
            "category": "needs_clinical_context",
            "explanation": (
                "The laboratory reference ranges differ between "
                "the two reports. The apparent change in status "
                "may be related to different laboratory criteria. "
                "Clinical interpretation requires additional context."
            ),
            "interpretation_basis": "reference_range_only",
        }

    if status_change == "moved_into_reference_range":

        return {
            "category": "potentially_favorable",
            "explanation": (
                "The value moved from outside the laboratory "
                "reference range to within it. This is a potentially "
                "favorable reference-range change, but does not "
                "independently establish clinical improvement. "
                "Test-specific interpretation and clinical context "
                "are required."
            ),
            "interpretation_basis": "reference_range_only",
        }

    if status_change == "moved_out_of_reference_range":

        return {
            "category": "potentially_unfavorable",
            "explanation": (
                "The value moved from within the laboratory "
                "reference range to outside it. This warrants "
                "clinical context and may merit professional review. "
                "It does not independently establish clinical "
                "deterioration."
            ),
            "interpretation_basis": "reference_range_only",
        }

    if status_change == "unchanged_status":

        if previous_status == "within_range":

            return {
                "category": "within_reference_range",
                "explanation": (
                    "The value was within the laboratory reference "
                    "range in both reports. This does not establish "
                    "that the numerical change is clinically "
                    "insignificant."
                ),
                "interpretation_basis": "reference_range_only",
            }

        return {
            "category": "persistent_abnormality",
            "explanation": (
                "The value remained outside the laboratory "
                "reference range in both reports. Its significance "
                "depends on the specific test, patient characteristics, "
                "and clinical context."
            ),
            "interpretation_basis": "reference_range_only",
        }

    return {
        "category": "needs_clinical_context",
        "explanation": (
            "The reference-range status changed, but the available "
            "information is insufficient to determine its clinical "
            "significance."
        ),
        "interpretation_basis": "reference_range_only",
    }


# ---------------------------------------------------------
# STEP 6: PATIENT AGE CALCULATION
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# STEP 7: OBSERVATION GROUPING
# ---------------------------------------------------------

def group_observations(observations):
    """Group observations by normalized test name."""

    grouped = {}

    for observation in observations:

        key = normalize_test_name(observation.test_name)

        if not key:
            continue

        grouped.setdefault(key, []).append(observation)

    return grouped


# ---------------------------------------------------------
# STEP 8: MAIN LONGITUDINAL COMPARISON SERVICE
# ---------------------------------------------------------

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

    Does not:
        - Diagnose medical conditions
        - Prescribe treatment
        - Recommend medication changes
        - Assume numerical direction means improvement
    """

    # -----------------------------------------------------
    # STEP 8.1: Validate input
    # -----------------------------------------------------

    if not condition_name or not condition_name.strip():

        return {
            "message": "A medical condition must be specified.",
            "comparisons": [],
        }

    condition_name = condition_name.strip()

    # -----------------------------------------------------
    # STEP 8.2: Retrieve patient with ownership validation
    # -----------------------------------------------------

    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.owner_id == owner_id
        )
    )

    if patient is None:

        return {
            "message": "Patient not found.",
            "comparisons": [],
        }

    # -----------------------------------------------------
    # STEP 8.3: Retrieve two latest eligible reports
    # -----------------------------------------------------

    documents = db.scalars(
        select(Document)
        .where(
            Document.patient_id == patient_id,
            Document.owner_id == owner_id,
            Document.condition_name.ilike(condition_name),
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
            "message": (
                "At least two completed reports are required "
                "for longitudinal comparison."
            ),
            "reports_found": len(documents),
            "comparisons": [],
        }

    latest_document = documents[0]
    previous_document = documents[1]

    # -----------------------------------------------------
    # STEP 8.4: Retrieve approved observations only
    # -----------------------------------------------------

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
    # -----------------------------------------------------
    # STEP 8.4.1: Handle reports without approved observations
    # -----------------------------------------------------

    if not previous_observations and not latest_observations:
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
                "previous": 0,
                "latest": 0,
            },
            "comparisons": [],
            "unmatched_tests": [],
            "ambiguous_tests": [],
            "message": (
                "No approved clinical observations are available "
                "in either report. Review the extracted observations "
                "before attempting a comparison."
            ),
        }
    # -----------------------------------------------------
    # STEP 8.5: Group observations
    # -----------------------------------------------------

    previous_grouped = group_observations(previous_observations)

    latest_grouped = group_observations(latest_observations)

    comparisons = []
    unmatched_tests = []
    ambiguous_tests = []

    # -----------------------------------------------------
    # STEP 8.6: Match observations between reports
    # -----------------------------------------------------

    for test_key, previous_items in previous_grouped.items():

        latest_items = latest_grouped.get(test_key)

        if not latest_items:

            unmatched_tests.append({
                "test_name": previous_items[0].test_name,
                "available_in": "previous_report",
            })

            continue

        # Multiple observations for the same test cannot
        # be safely matched without additional metadata.
        if len(previous_items) != 1 or len(latest_items) != 1:

            ambiguous_tests.append({
                "test_name": previous_items[0].test_name,
                "reason": (
                    "Multiple observations found for this test. "
                    "Automatic matching was skipped."
                ),
            })

            continue

        previous = previous_items[0]
        latest = latest_items[0]

        # -------------------------------------------------
        # STEP 8.7: Check unit compatibility
        # -------------------------------------------------

        previous_unit = normalize_unit(previous.unit)
        latest_unit = normalize_unit(latest.unit)

        if previous_unit != latest_unit:

            comparisons.append({
                "test_name": previous.test_name,
                "comparison_status": "incompatible_units",
                "previous_unit": previous.unit,
                "latest_unit": latest.unit,
                "message": (
                    "The units differ between reports. "
                    "Numerical comparison was skipped."
                ),
            })

            continue

        # -------------------------------------------------
        # STEP 8.8: Require numeric values
        # -------------------------------------------------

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
                "message": (
                    "One or both observations do not contain "
                    "a usable numeric value."
                ),
            })

            continue

        # -------------------------------------------------
        # STEP 8.9: Calculate numerical changes
        # -------------------------------------------------

        value_comparison = compare_values(
            previous.numeric_value,
            latest.numeric_value,
        )

        # -------------------------------------------------
        # STEP 8.10: Classify both reference-range statuses
        # -------------------------------------------------

        previous_status = classify_clinical_value(
            previous.numeric_value,
            previous.reference_range
        )

        latest_status = classify_clinical_value(
            latest.numeric_value,
            latest.reference_range
        )

        # -------------------------------------------------
        # STEP 8.11: Interpret reference-range movement
        # -------------------------------------------------

        status_change = interpret_status_change(
            previous_status,
            latest_status
        )

        # -------------------------------------------------
        # STEP 8.12: Interpret clinical trend conservatively
        # -------------------------------------------------

        trend_interpretation = interpret_clinical_trend(
            previous_status=previous_status,
            latest_status=latest_status,
            status_change=status_change,
            previous_reference_range=previous.reference_range,
            latest_reference_range=latest.reference_range,
        )

        # -------------------------------------------------
        # STEP 8.13: Build comparison result
        # -------------------------------------------------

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

    # -----------------------------------------------------
    # STEP 8.14: Identify tests newly present in latest report
    # -----------------------------------------------------

    for test_key, latest_items in latest_grouped.items():

        if test_key not in previous_grouped:

            unmatched_tests.append({
                "test_name": latest_items[0].test_name,
                "available_in": "latest_report",
            })

    # -----------------------------------------------------
    # STEP 8.15: Return complete comparison response
    # -----------------------------------------------------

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

        "interpretation_notice": (
            "Numerical changes and reference-range classifications "
            "are descriptive. They do not independently establish "
            "clinical improvement, deterioration, or diagnosis. "
            "Interpretation requires test-specific and patient-specific "
            "clinical context."
        ),
    }
