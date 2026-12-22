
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


def extract_lab_observations(text):

    observations = []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # Sort aliases by length to prioritize longer names
    aliases = []

    for test_name, names in LAB_TESTS.items():

        for alias in names:

            aliases.append((alias, test_name))

    aliases.sort(key=lambda x: len(x[0]), reverse=True)

    value_pattern = re.compile(
        r"^\s*([-+]?\d+(?:\.\d+)?)"
        r"\s*"
        r"([a-zA-Zµμ/%][a-zA-Z0-9µμ/%^._-]*)?"
    )

    for index, line in enumerate(lines):

        matched_test = None
        remaining_text = ""

        # Identify laboratory test name
        for alias, test_name in aliases:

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

        # Case 1: Value and unit on the same line
        if remaining_text:

            candidate = remaining_text

            if index + 1 < len(lines):
                candidate += " " + lines[index + 1]

        # Case 2: Value on the next line, unit after it
        else:

            if index + 1 >= len(lines):
                continue

            candidate = lines[index + 1]

            if index + 2 < len(lines):
                candidate += " " + lines[index + 2]

        value_match = value_pattern.search(candidate)

        if not value_match:
            continue

        value_text = value_match.group(1)

        unit = value_match.group(2)

        # Extract optional reference range
        reference_range = None

        range_match = re.search(
            r"[\(\[]\s*"
            r"([<>]?\s*\d+(?:\.\d+)?"
            r"\s*(?:-|to)\s*"
            r"[<>]?\s*\d+(?:\.\d+)?)"
            r"\s*[\)\]]",
            candidate,
            re.IGNORECASE
        )

        if range_match:
            reference_range = range_match.group(1)

        observations.append({

            "test_name": matched_test,

            "value_text": value_text,

            "numeric_value": float(value_text),

            "unit": unit,

            "reference_range": reference_range,

            "source_text": line + " | " + candidate,

            "extraction_method": "rule_based",

            "confidence": 0.95

        })

    return observations
