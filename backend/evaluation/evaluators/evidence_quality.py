
from functools import lru_cache

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# --------------------------------------------------
# Configuration
# --------------------------------------------------

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

SEMANTIC_SIMILARITY_THRESHOLD = 0.80


# --------------------------------------------------
# Text normalization
# --------------------------------------------------

def normalize_text(text: str) -> str:
    """Normalize text for consistent exact matching."""
    return " ".join(text.lower().strip().split())


# --------------------------------------------------
# Load embedding model once
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_embedding_model():
    """
    Load the sentence transformer only once.
    Subsequent evaluations reuse the same model.
    """
    return SentenceTransformer(EMBEDDING_MODEL_NAME)


# --------------------------------------------------
# Exact lexical matching
# --------------------------------------------------

def calculate_evidence_metrics(
    extracted_evidence: list,
    expected_evidence: list
) -> dict:
    """
    Calculate evidence precision, recall, and F1
    using one-to-one normalized exact matching.
    """

    extracted = [
        normalize_text(item)
        for item in extracted_evidence
    ]

    expected = [
        normalize_text(item)
        for item in expected_evidence
    ]

    matched_extracted = set()
    matched_expected = set()

    for expected_index, expected_item in enumerate(expected):

        for extracted_index, extracted_item in enumerate(extracted):

            if extracted_index in matched_extracted:
                continue

            if expected_item == extracted_item:
                matched_expected.add(expected_index)
                matched_extracted.add(extracted_index)
                break

    tp = len(matched_expected)
    fp = len(extracted) - tp
    fn = len(expected) - tp

    if not extracted and not expected:
        precision = recall = f1 = 1.0

    else:
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4)
    }


# --------------------------------------------------
# Semantic evidence matching
# --------------------------------------------------

def calculate_semantic_evidence_metrics(
    extracted_evidence: list,
    expected_evidence: list,
    threshold: float = SEMANTIC_SIMILARITY_THRESHOLD
) -> dict:
    """
    Calculate semantic precision, recall, and F1
    using sentence embeddings and one-to-one matching.

    Similarity is calculated using cosine similarity.

    Each extracted statement and expected statement
    can participate in at most one match.
    """

    extracted = [
        str(item).strip()
        for item in extracted_evidence
        if str(item).strip()
    ]

    expected = [
        str(item).strip()
        for item in expected_evidence
        if str(item).strip()
    ]

    if not extracted and not expected:
        return {
            "true_positives": 0,
            "false_positives": 0,
            "false_negatives": 0,
            "precision": 1.0,
            "recall": 1.0,
            "f1_score": 1.0,
            "matched_pairs": [],
            "similarity_threshold": threshold
        }

    if not extracted:
        return {
            "true_positives": 0,
            "false_positives": 0,
            "false_negatives": len(expected),
            "precision": 0.0,
            "recall": 0.0,
            "f1_score": 0.0,
            "matched_pairs": [],
            "similarity_threshold": threshold
        }

    if not expected:
        return {
            "true_positives": 0,
            "false_positives": len(extracted),
            "false_negatives": 0,
            "precision": 0.0,
            "recall": 1.0,
            "f1_score": 0.0,
            "matched_pairs": [],
            "similarity_threshold": threshold
        }

    model = get_embedding_model()

    extracted_embeddings = model.encode(
        extracted,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    expected_embeddings = model.encode(
        expected,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    similarity_matrix = cosine_similarity(
        expected_embeddings,
        extracted_embeddings
    )

    # Build all candidate matches above the threshold.
    candidates = []

    for expected_index in range(len(expected)):
        for extracted_index in range(len(extracted)):

            similarity = float(
                similarity_matrix[expected_index][extracted_index]
            )

            if similarity >= threshold:
                candidates.append(
                    (
                        similarity,
                        expected_index,
                        extracted_index
                    )
                )

    # Highest similarity matches are considered first.
    candidates.sort(reverse=True)

    matched_expected = set()
    matched_extracted = set()
    matched_pairs = []

    # Greedy one-to-one matching.
    for similarity, expected_index, extracted_index in candidates:

        if expected_index in matched_expected:
            continue

        if extracted_index in matched_extracted:
            continue

        matched_expected.add(expected_index)
        matched_extracted.add(extracted_index)

        matched_pairs.append({
            "expected": expected[expected_index],
            "extracted": extracted[extracted_index],
            "similarity": round(similarity, 4)
        })

    tp = len(matched_pairs)
    fp = len(extracted) - tp
    fn = len(expected) - tp

    precision = tp / len(extracted)
    recall = tp / len(expected)

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "matched_pairs": matched_pairs,
        "similarity_threshold": threshold
    }


# --------------------------------------------------
# Complete evidence quality evaluator
# --------------------------------------------------

def evaluate_evidence_quality(
    article: dict,
    extracted_evidence: dict,
    expected: dict
) -> dict:

    abstract = normalize_text(
        article.get("abstract", "")
    )

    evidence = extracted_evidence.get(
        "relevant_evidence", []
    )

    missing = extracted_evidence.get(
        "missing_information", []
    )

    relevant_required = expected.get(
        "relevant_evidence_required", False
    )

    expected_evidence = expected.get(
        "expected_evidence", []
    )

    evidence_present = len(evidence) > 0

    # Check whether extracted evidence exists in the abstract.
    traceable_count = sum(
        1 for item in evidence
        if normalize_text(item) in abstract
    )

    if evidence:
        traceability = traceable_count / len(evidence)
    else:
        traceability = (
            1.0 if not relevant_required else 0.0
        )

    # Preserve existing pass/fail logic.
    if relevant_required:
        extraction_passed = (
            evidence_present and traceability == 1.0
        )
    else:
        extraction_passed = not evidence_present

    # Lexical reference-based metrics.
    reference_metrics = calculate_evidence_metrics(
        evidence,
        expected_evidence
    )

    # Semantic reference-based metrics.
    semantic_metrics = calculate_semantic_evidence_metrics(
        evidence,
        expected_evidence
    )

    return {
        "passed": extraction_passed,
        "evidence_present": evidence_present,
        "expected_evidence": relevant_required,
        "traceable_count": traceable_count,
        "total_evidence": len(evidence),
        "traceability": round(traceability, 2),
        "missing_information_count": len(missing),

        # Existing lexical metrics
        **reference_metrics,

        # New semantic metrics
        "semantic_metrics": semantic_metrics
    }
