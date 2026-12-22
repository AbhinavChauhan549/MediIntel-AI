
import re


SECTION_HEADINGS = {

    "patient_information": [
        "patient information",
        "patient details",
        "patient demographics"
    ],

    "clinical_history": [
        "clinical history",
        "history",
        "indication",
        "reason for examination"
    ],

    "findings": [
        "findings",
        "observations",
        "examination findings"
    ],

    "impression": [
        "impression",
        "conclusion",
        "interpretation"
    ],

    "diagnosis": [
        "diagnosis",
        "final diagnosis",
        "discharge diagnosis"
    ],

    "medications": [
        "medications",
        "medicines",
        "prescribed medicines",
        "medication details"
    ],

    "lab_results": [
        "laboratory results",
        "lab results",
        "investigations",
        "test results",
        "complete blood count"
    ],

    "treatment": [
        "treatment",
        "treatment given",
        "management"
    ],

    "recommendations": [
        "recommendations",
        "advice",
        "follow-up",
        "discharge instructions"
    ]
}


def normalize_heading(line: str):

    line = line.strip().lower()

    # Remove numbering and trailing punctuation
    line = re.sub(r"^[\d.\-\s]+", "", line)

    line = line.strip(" :.-\t")

    return line


def identify_heading(line: str):

    normalized = normalize_heading(line)

    for section, headings in SECTION_HEADINGS.items():

        for heading in headings:

            if normalized == heading:
                return section

            if normalized.startswith(heading + ":"):
                return section

    return None


def extract_sections(text: str):

    sections = {}

    current_section = "general"

    sections[current_section] = []

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        detected_section = identify_heading(line)

        if detected_section:

            current_section = detected_section

            if current_section not in sections:
                sections[current_section] = []

            # Don't store the heading itself as content
            continue

        sections.setdefault(current_section, []).append(line)

    # Convert lists to strings
    result = {}

    for section, lines in sections.items():

        content = "\n".join(lines).strip()

        if content:
            result[section] = content

    return result
