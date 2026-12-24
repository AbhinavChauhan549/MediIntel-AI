import pytest

from app.services.clinical_comparison import (
    normalize_test_name,
    normalize_unit,
    compare_values,
    classify_clinical_value,
    interpret_status_change,
    interpret_clinical_trend,
    calculate_age,
)


# ---------------------------------------------------------
# TEST 1: TEST NAME NORMALIZATION
# ---------------------------------------------------------

def test_normalize_test_name():
    assert normalize_test_name("  HbA1c   ") == "hba1c"


# ---------------------------------------------------------
# TEST 2: UNIT NORMALIZATION
# ---------------------------------------------------------

def test_normalize_unit():
    assert normalize_unit(" mg/dL ") == "mg/dl"


def test_normalize_empty_unit():
    assert normalize_unit(None) == ""


# ---------------------------------------------------------
# TEST 3: NUMERICAL COMPARISON
# ---------------------------------------------------------

def test_compare_values_increased():
    result = compare_values(100, 120)

    assert result["difference"] == 20
    assert result["percentage_change"] == 20
    assert result["direction"] == "increased"


def test_compare_values_decreased():
    result = compare_values(100, 80)

    assert result["difference"] == -20
    assert result["percentage_change"] == -20
    assert result["direction"] == "decreased"


def test_compare_values_unchanged():
    result = compare_values(100, 100)

    assert result["difference"] == 0
    assert result["percentage_change"] == 0
    assert result["direction"] == "unchanged"


def test_compare_values_previous_zero():
    result = compare_values(0, 10)

    assert result["difference"] == 10
    assert result["percentage_change"] is None


# ---------------------------------------------------------
# TEST 4: REFERENCE RANGE CLASSIFICATION
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "value, reference_range, expected",
    [
        (14, "12 - 16", "within_range"),
        (10, "12 - 16", "below_range"),
        (18, "12 - 16", "above_range"),
        (150, "< 200", "within_range"),
        (220, "< 200", "above_range"),
        (70, "> 60", "within_range"),
        (50, "> 60", "below_range"),
        (None, "12 - 16", "unknown"),
        (14, None, "unknown"),
        (14, "invalid range", "unknown"),
    ],
)
def test_classify_clinical_value(
    value,
    reference_range,
    expected,
):
    assert classify_clinical_value(
        value,
        reference_range,
    ) == expected


# ---------------------------------------------------------
# TEST 5: REFERENCE STATUS CHANGE
# ---------------------------------------------------------

def test_status_moved_into_range():
    assert interpret_status_change(
        "above_range",
        "within_range",
    ) == "moved_into_reference_range"


def test_status_moved_out_of_range():
    assert interpret_status_change(
        "within_range",
        "below_range",
    ) == "moved_out_of_reference_range"


def test_status_unchanged():
    assert interpret_status_change(
        "within_range",
        "within_range",
    ) == "unchanged_status"


def test_status_insufficient_data():
    assert interpret_status_change(
        "unknown",
        "within_range",
    ) == "insufficient_reference_data"


# ---------------------------------------------------------
# TEST 6: CONSERVATIVE CLINICAL TREND
# ---------------------------------------------------------

def test_potentially_favorable_trend():
    result = interpret_clinical_trend(
        previous_status="above_range",
        latest_status="within_range",
        status_change="moved_into_reference_range",
        previous_reference_range="12 - 16",
        latest_reference_range="12 - 16",
    )

    assert result["category"] == "potentially_favorable"


def test_potentially_unfavorable_trend():
    result = interpret_clinical_trend(
        previous_status="within_range",
        latest_status="above_range",
        status_change="moved_out_of_reference_range",
        previous_reference_range="12 - 16",
        latest_reference_range="12 - 16",
    )

    assert result["category"] == "potentially_unfavorable"


def test_different_reference_ranges_need_context():
    result = interpret_clinical_trend(
        previous_status="above_range",
        latest_status="within_range",
        status_change="moved_into_reference_range",
        previous_reference_range="12 - 16",
        latest_reference_range="11 - 15",
    )

    assert result["category"] == "needs_clinical_context"


# ---------------------------------------------------------
# TEST 7: PATIENT AGE CALCULATION
# ---------------------------------------------------------

from datetime import date


def test_calculate_age():
    assert calculate_age(
        date(1990, 5, 10),
        date(2026, 5, 10),
    ) == 36


def test_calculate_age_before_birthday():
    assert calculate_age(
        date(1990, 5, 10),
        date(2026, 5, 9),
    ) == 35


def test_calculate_age_missing_date_of_birth():
    assert calculate_age(
        None,
        date(2026, 5, 10),
    ) is None

# ---------------------------------------------------------
# TEST 8: REFERENCE-RANGE THRESHOLD BOUNDARIES
# ---------------------------------------------------------

def test_exclusive_upper_threshold():
    # For < 200, exactly 200 is outside the permitted range.
    assert classify_clinical_value(
        200,
        "< 200",
    ) == "above_range"


def test_inclusive_upper_threshold():
    # For <= 200, exactly 200 is within the permitted range.
    assert classify_clinical_value(
        200,
        "<= 200",
    ) == "within_range"


def test_exclusive_lower_threshold():
    # For > 60, exactly 60 is outside the permitted range.
    assert classify_clinical_value(
        60,
        "> 60",
    ) == "below_range"


def test_inclusive_lower_threshold():
    # For >= 60, exactly 60 is within the permitted range.
    assert classify_clinical_value(
        60,
        ">= 60",
    ) == "within_range"