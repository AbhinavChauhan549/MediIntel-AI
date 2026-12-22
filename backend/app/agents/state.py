
from typing import TypedDict, Any


class ResearchState(TypedDict, total=False):

    # Original inputs
    article: dict[str, Any]
    question: str
    original_question: str
    conversation_history: list[dict[str, str]]

    # Context-aware question
    resolved_question: str

    # Agent outputs
    query_analysis: dict[str, Any]
    extracted_evidence: dict[str, Any]
    critical_analysis: dict[str, Any]
    research_answer: dict[str, Any]

    # Output grounding verification
    grounding_result: dict[str, Any]

    # Number of answer correction attempts
    correction_attempts: int

    # Workflow metadata
    errors: list[str]
