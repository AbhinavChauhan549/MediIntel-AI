
import re


LAB_TESTS = {
    "Hemoglobin": ["hemoglobin", "haemoglobin", "hb"],
    "RBC": ["rbc", "red blood cells"],
    "WBC": ["wbc", "white blood cells", "total leukocyte count"],
    "Platelets": ["platelets", "platelet count"],
    "Hematocrit": ["hematocrit", "haematocrit", "pcv"],
    "Glucose": ["glucose", "blood sugar"],
    "Creatinine": ["creatinine", "serum creatinine"],
    "Cholesterol": ["cholesterol", "total cholesterol"],
    "Triglycerides": ["triglycerides", "triglyceride"],
    "Urea": ["urea", "blood urea"]
}


# ---------------------------------------------------------
# VALUE AND UNIT EXTRACTION
# ---------------------------------------------------------

VALUE_PATTERN = re.compile(
    r"^\s*([-+]?\d+(?:\.\d+)?)"
    r"\s*"
    r"([a-zA-Zµμ/%][a-zA-Z0-9µμ/%^._-]*)?"
)


# ---------------------------------------------------------
# REFERENCE RANGE EXTRACTION
# ---------------------------------------------------------

NUMBER = r"[-+]?\d+(?:\.\d+)?"

REFERENCE_RANGE_PATTERNS = [

    # Range: (70-100), [70-100], 70-100, 70 to 100
    re.compile(
        rf"[\(\[]?\s*({NUMBER})\s*(?:-|–|—|to)\s*"
        rf"({NUMBER})\s*[\)\]]?",
        re.IGNORECASE
    ),

    # Upper/lower limits: <100, <=100, >60, >=60
    re.compile(
        rf"(<=|>=|<|>)\s*({NUMBER})",
        re.IGNORECASE
    ),

    # Textual limits: Less than 100, Greater than 60
    re.compile(
        rf"\b(less than|greater than|below|above)\s*({NUMBER})",
        re.IGNORECASE
    )
]


def extract_reference_range(text):
    """
    Extract common laboratory reference-range formats.

    Supported examples:
        (70-100)
        [70-100]
        70-100
        70 to 100
        <100
        <=100
        >60
        >=60
        Less than 100
        Greater than 60

    Returns the normalized reference range or None.

    Does not infer a reference range when none is present.
    """

    if not text:
        return None

    # First check explicit numeric intervals.
    range_match = REFERENCE_RANGE_PATTERNS[0].search(text)

    if range_match:

        lower = float(range_match.group(1))
        upper = float(range_match.group(2))

        if lower <= upper:

            return (
                f"{range_match.group(1)}-"
                f"{range_match.group(2)}"
            )

    # Check symbolic thresholds.
    limit_match = REFERENCE_RANGE_PATTERNS[1].search(text)

    if limit_match:

        operator = limit_match.group(1)
        value = limit_match.group(2)

        return f"{operator}{value}"

    # Check textual thresholds.
    text_match = REFERENCE_RANGE_PATTERNS[2].search(text)

    if text_match:

        description = text_match.group(1).lower()
        value = text_match.group(2)

        if description == "less than":
            return f"<{value}"

        if description == "greater than":
            return f">{value}"

        if description == "below":
            return f"<{value}"

        if description == "above":
            return f">{value}"

    return None


# ---------------------------------------------------------
# LABORATORY TEST ALIAS PREPARATION
# ---------------------------------------------------------

def build_test_aliases():
    """Build aliases and prioritize longer test names."""

    aliases = []

    for test_name, names in LAB_TESTS.items():

        for alias in names:

            aliases.append((alias, test_name))

    aliases.sort(
        key=lambda item: len(item[0]),
        reverse=True
    )

    return aliases


LAB_TEST_ALIASES = build_test_aliases()


# ---------------------------------------------------------
# MAIN EXTRACTION FUNCTION
# ---------------------------------------------------------

def extract_lab_observations(text):

    observations = []

    if not text:
        return observations

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):

        matched_test = None
        remaining_text = ""

        # -------------------------------------------------
        # Identify laboratory test name
        # -------------------------------------------------

        for alias, test_name in LAB_TEST_ALIASES:

            pattern = (
                r"^\s*" + re.escape(alias) +
                r"\s*(?::|-)?\s*(.*)$"
            )

            match = re.match(
                pattern,
                line,
                re.IGNORECASE
            )

            if match:

                matched_test = test_name
                remaining_text = match.group(1).strip()

                break

        if matched_test is None:
            continue

        # -------------------------------------------------
        # Build candidate text for value extraction
        # -------------------------------------------------

        if remaining_text:

            candidate = remaining_text

            if index + 1 < len(lines):
                candidate += " " + lines[index + 1]

        else:

            if index + 1 >= len(lines):
                continue

            candidate = lines[index + 1]

            if index + 2 < len(lines):
                candidate += " " + lines[index + 2]

        # -------------------------------------------------
        # Extract numeric value and unit
        # -------------------------------------------------

        value_match = VALUE_PATTERN.search(candidate)

        if not value_match:
            continue

        value_text = value_match.group(1)

        unit = value_match.group(2)

        numeric_value = float(value_text)

        # -------------------------------------------------
        # Extract reference range
        # -------------------------------------------------

        reference_range = extract_reference_range(candidate)

        # -------------------------------------------------
        # Store observation
        # -------------------------------------------------

        observations.append({

            "test_name": matched_test,

            "value_text": value_text,

            "numeric_value": numeric_value,

            "unit": unit,

            "reference_range": reference_range,

            "source_text": line + " | " + candidate,

            "extraction_method": "rule_based",

            "confidence": 0.95

        })

    return observations
