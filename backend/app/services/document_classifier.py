
import re


DOCUMENT_KEYWORDS = {

    "blood_report": [
        "hemoglobin",
        "haemoglobin",
        "platelets",
        "rbc",
        "wbc",
        "complete blood count",
        "cbc",
        "hematocrit",
        "blood glucose",
        "serum creatinine",
        "cholesterol",
        "triglycerides",
        "reference range"
    ],

    "prescription": [
        "prescription",
        "medication",
        "dosage",
        "tablet",
        "capsule",
        "take once daily",
        "twice daily",
        "after meals",
        "before meals",
        "prescribed by"
    ],

    "discharge_summary": [
        "discharge summary",
        "date of admission",
        "date of discharge",
        "discharge diagnosis",
        "hospital course",
        "discharge instructions",
        "treatment given",
        "follow-up advice"
    ],

    "radiology_report": [
        "radiology report",
        "ct scan",
        "mri",
        "x-ray",
        "xray",
        "ultrasound",
        "imaging findings",
        "impression",
        "radiological findings",
        "contrast enhanced"
    ],

    "medical_history": [
        "medical history",
        "past medical history",
        "family history",
        "surgical history",
        "allergies",
        "chronic conditions",
        "previous illness",
        "social history"
    ]
}


def classify_document(text: str):

    text = text.lower()

    scores = {}

    # Calculate keyword scores
    for category, keywords in DOCUMENT_KEYWORDS.items():

        score = 0

        for keyword in keywords:

            if keyword in text:
                score += 1

        scores[category] = score

    # Sort categories by score
    ranked_categories = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_category, best_score = ranked_categories[0]

    second_score = ranked_categories[1][1]

    # Insufficient evidence
    if best_score < 2:

        return {
            "document_type": "unknown",
            "confidence": 0.0,
            "method": "keyword_rules_v1",
            "scores": scores
        }

    # Heuristic confidence, not a calibrated probability
    confidence = best_score / (
        best_score + second_score + 2
    )

    return {
        "document_type": best_category,
        "confidence": round(confidence, 2),
        "method": "keyword_rules_v1",
        "scores": scores
    }
