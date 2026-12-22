
from pydantic import BaseModel, Field


class QueryAnalysis(BaseModel):
    question_type: str = Field(
        description="Type of biomedical research question"
    )
    research_keywords: list[str] = Field(
        description="Important research keywords"
    )
    information_needed: list[str] = Field(
        description="Information required to answer the question"
    )


class EvidenceExtraction(BaseModel):
    relevant_evidence: list[str] = Field(
        description="Evidence explicitly present in the abstract"
    )
    missing_information: list[str] = Field(
        description="Information not available in the abstract"
    )
    evidence_summary: str


class CriticalAnalysis(BaseModel):
    evidence_sufficiency: str = Field(
        description="sufficient, partially_sufficient, or insufficient"
    )
    limitations: list[str]
    conflicting_evidence: list[str]
    analysis: str


class ResearchAnswer(BaseModel):
    answer: str
    evidence_basis: str
    limitations: list[str]


class OutputGroundingResult(BaseModel):
    grounded: bool = Field(
        description=(
            "True only when all material factual claims in the "
            "answer are supported by the supplied article abstract. "
            "False if any material claim is unsupported, contradicted, "
            "or cannot be verified."
        )
    )

    unsupported_claims: list[str] = Field(
        description=(
            "Specific claims in the generated answer that are "
            "unsupported, contradicted, or unverifiable from the abstract."
        )
    )

    correction_guidance: list[str] = Field(
        description=(
            "Specific changes required to make the answer consistent "
            "with the supplied abstract."
        )
    )

    verification_summary: str = Field(
        description="Brief explanation of the grounding decision."
    )


class ContextualQueryAnalysis(BaseModel):

    is_follow_up: bool = Field(
        description=(
            "True if the current question depends on previous "
            "conversation messages; otherwise false."
        )
    )

    resolved_question: str = Field(
        description=(
            "A standalone version of the user's current question. "
            "Resolve references such as it, this study, its results, "
            "and those limitations using conversation history."
        )
    )

    question_type: str = Field(
        description="Type of biomedical research question."
    )

    research_keywords: list[str] = Field(
        description="Important biomedical research keywords."
    )

    information_needed: list[str] = Field(
        description=(
            "Information required to answer the resolved question "
            "using only the supplied article."
        )
    )
