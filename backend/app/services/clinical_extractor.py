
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
    # Numeric intervals: 70-100, 70–100, 70 to 100
    re.compile(
        rf"[\(\[]?\s*({NUMBER})\s*(?:-|–|—|to)\s*"
        rf"({NUMBER})\s*[\)\]]?",
        re.IGNORECASE
    ),

    # Symbolic thresholds: <100, <=100, >60, >=60
    re.compile(
        rf"(<=|>=|<|>)\s*({NUMBER})",
        re.IGNORECASE
    ),

    # Textual thresholds
    re.compile(
        rf"\b(less than|greater than|below|above)\s*({NUMBER})",
        re.IGNORECASE
    )
]


def extract_reference_range(text):
    """Extract explicit laboratory reference ranges."""

    if not text:
        return None

    # Numeric intervals
    range_match = REFERENCE_RANGE_PATTERNS[0].search(text)

    if range_match:
        lower = float(range_match.group(1))
        upper = float(range_match.group(2))

        if lower <= upper:
            return (
                f"{range_match.group(1)}-"
                f"{range_match.group(2)}"
            )

    # Symbolic thresholds
    limit_match = REFERENCE_RANGE_PATTERNS[1].search(text)

    if limit_match:
        return f"{limit_match.group(1)}{limit_match.group(2)}"

    # Textual thresholds
    text_match = REFERENCE_RANGE_PATTERNS[2].search(text)

    if text_match:
        description = text_match.group(1).lower()
        value = text_match.group(2)

        if description in ("less than", "below"):
            return f"<{value}"

        if description in ("greater than", "above"):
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
# TEST IDENTIFICATION
# ---------------------------------------------------------

def identify_test(line):
    """Identify a supported laboratory test at the start of a line."""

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
            return test_name, match.group(1).strip()

    return None, ""


# ---------------------------------------------------------
# SECTION AND NOTE DETECTION
# ---------------------------------------------------------

def is_section_or_note(line):
    """Detect headings and report notes that end observation text."""

    patterns = [
        r"^\s*\d+\s*[\.\)]\s+",  # 2. BIOCHEMISTRY
        r"^\s*note\s*:",
        r"^\s*comments?\s*:",
        r"^\s*interpretation\s*:",
        r"^\s*conclusion\s*:",
        r"^\s*disclaimer\s*:"
    ]

    return any(
        re.match(pattern, line, re.IGNORECASE)
        for pattern in patterns
    )


# ---------------------------------------------------------
# MAIN EXTRACTION FUNCTION
# ---------------------------------------------------------

def extract_lab_observations(text):
    """
    Extract laboratory observations from document text.

    Supports:
    1. Inline reports:
       Hemoglobin 13.5 g/dL (12-16)

    2. Column-oriented reports:
       Hemoglobin
       13.5
       g/dL
       12-16

    Stops collecting observation text when another test,
    section heading, or report note is encountered.
    """

    observations = []

    if not text:
        return observations

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):

        matched_test, remaining_text = identify_test(line)

        if matched_test is None:
            continue

        # -------------------------------------------------
        # Collect text following the test name
        # -------------------------------------------------

        candidate_parts = []

        if remaining_text:
            candidate_parts.append(remaining_text)

        for next_index in range(
            index + 1,
            min(index + 5, len(lines))
        ):

            next_line = lines[next_index]

            # Stop at another recognized laboratory test.
            next_test, _ = identify_test(next_line)

            if next_test is not None:
                break

            # Stop at section headings and report notes.
            if is_section_or_note(next_line):
                break

            # Ignore table headings.
            if next_line.lower() in {
                "test",
                "result",
                "unit",
                "reference range"
            }:
                continue

            candidate_parts.append(next_line)

        candidate = " ".join(candidate_parts).strip()

        if not candidate:
            continue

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
