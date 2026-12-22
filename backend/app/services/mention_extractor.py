
import re
import spacy

nlp = spacy.load("en_core_web_sm")

MEDICATION_NAMES = [
    "paracetamol",
    "acetaminophen",
    "ibuprofen",
    "amoxicillin",
    "azithromycin",
    "metformin",
    "insulin",
    "aspirin",
    "atorvastatin",
    "omeprazole",
    "pantoprazole"
]

DIAGNOSIS_NAMES = [
    "type 2 diabetes mellitus",
    "diabetes mellitus",
    "hypertension",
    "asthma",
    "pneumonia",
    "anemia",
    "anaemia",
    "coronary artery disease",
    "chronic kidney disease"
]


def extract_mentions(text):

    mentions = []

    doc = nlp(text)

    for sentence in doc.sents:

        sentence_text = sentence.text.strip()
        normalized = sentence_text.lower()

        # Medication extraction
        for medication in sorted(
            MEDICATION_NAMES,
            key=len,
            reverse=True
        ):

            pattern = r"\b" + re.escape(medication) + r"\b"

            if re.search(pattern, normalized):

                mentions.append({
                    "entity_type": "medication",
                    "entity_text": medication,
                    "context": sentence_text,
                    "extraction_method": "dictionary_rules",
                    "confidence": 0.90
                })

        # Diagnosis extraction
        for diagnosis in sorted(
            DIAGNOSIS_NAMES,
            key=len,
            reverse=True
        ):

            pattern = r"\b" + re.escape(diagnosis) + r"\b"

            if re.search(pattern, normalized):

                mentions.append({
                    "entity_type": "diagnosis",
                    "entity_text": diagnosis,
                    "context": sentence_text,
                    "extraction_method": "dictionary_rules",
                    "confidence": 0.90
                })

                # Stop after the longest matching diagnosis
                break

    return mentions
