
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Depends
from app.agents.graph import research_graph

from app.services.research.pubmed_service import search_pubmed
from app.services.research.europe_pmc_service import search_europe_pmc

from app.dependencies.auth import get_current_user

from app.services.research.summarizer import (
    summarize_research_article
)

from app.services.research.research_chat_service import (
    answer_research_question
)

from app.models.user import User
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.connection import get_db
from app.models.research_conversation import (
    ResearchConversation,
    ResearchMessage
)
from app.core.llm import LLMProvidersUnavailable

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/research",
    tags=["Biomedical Research"]
)


# =========================================================
# PYDANTIC SCHEMAS
# =========================================================

class ResearchSummaryRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=1000)
    abstract: str = Field(..., min_length=1, max_length=15000)

    source: str | None = None
    authors: list[str] | str | None = None
    journal: str | None = None
    publication_year: int | str | None = None
    pmid: str | None = None
    doi: str | None = None
    url: str | None = None


class ResearchChatRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=1000)
    abstract: str = Field(..., min_length=1, max_length=15000)

    question: str = Field(..., min_length=1, max_length=3000)

    source: str | None = None
    authors: list[str] | str | None = None
    journal: str | None = None
    publication_year: int | str | None = None
    pmid: str | None = None
    doi: str | None = None
    url: str | None = None

    conversation_history: list[dict[str, str]] = Field(
        default_factory=list
    )

class ResearchConversationCreate(BaseModel):
    article_title: str = Field(min_length=1, max_length=1000)
    article_abstract: str = Field(min_length=1)

    source: str | None = None
    pmid: str | None = None
    doi: str | None = None
    journal: str | None = None
    publication_year: int | None = None
    article_url: str | None = None


class ResearchMessageCreate(BaseModel):
    question: str = Field(min_length=1, max_length=3000)

# =========================================================
# HELPER FUNCTIONS
# =========================================================

def handle_search_error(provider: str, error: Exception):
    logger.exception("%s research search failed", provider)

    raise HTTPException(
        status_code=502,
        detail=f"{provider} research service is currently unavailable."
    )


def get_article_identifier(article: dict[str, Any]) -> str:
    """
    Generate a unique identifier for an article.
    Priority: PMID -> DOI -> Title.
    """

    pmid = article.get("pmid")
    doi = article.get("doi")
    title = (article.get("title") or "").strip().lower()

    if pmid:
        return f"pmid:{pmid}"

    if doi:
        return f"doi:{doi.lower()}"

    if title:
        return f"title:{title}"

    return ""


def deduplicate_articles(articles: list[dict]) -> list[dict]:
    """
    Remove duplicate articles using PMID, DOI or title.
    """

    unique_articles = []
    seen = set()

    for article in articles:
        identifier = get_article_identifier(article)

        if not identifier:
            continue

        if identifier in seen:
            continue

        seen.add(identifier)
        unique_articles.append(article)

    return unique_articles

def serialize_research_message(message: ResearchMessage):
    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "created_at": message.created_at
    }


def serialize_research_conversation(conversation: ResearchConversation):
    return {
        "id": conversation.id,
        "article_title": conversation.article_title,
        "article_abstract": conversation.article_abstract,
        "source": conversation.source,
        "pmid": conversation.pmid,
        "doi": conversation.doi,
        "journal": conversation.journal,
        "publication_year": conversation.publication_year,
        "article_url": conversation.article_url,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at
    }

# =========================================================
# PUBMED SEARCH
# =========================================================

@router.get("/pubmed")
def pubmed_search(
    query: str = Query(..., min_length=2, max_length=300),
    limit: int = Query(5, ge=1, le=20)
):

    try:
        articles = search_pubmed(
            query=query,
            max_results=limit
        )

        return {
            "provider": "PubMed",
            "query": query,
            "total": len(articles),
            "articles": articles
        }

    except Exception as error:
        handle_search_error("PubMed", error)


# =========================================================
# EUROPE PMC SEARCH
# =========================================================

@router.get("/europe-pmc")
def europe_pmc_search(
    query: str = Query(..., min_length=2, max_length=300),
    limit: int = Query(5, ge=1, le=20)
):

    try:
        articles = search_europe_pmc(
            query=query,
            max_results=limit
        )

        return {
            "provider": "Europe PMC",
            "query": query,
            "total": len(articles),
            "articles": articles
        }

    except Exception as error:
        handle_search_error("Europe PMC", error)


# =========================================================
# COMBINED RESEARCH SEARCH
# =========================================================

@router.get("/search")
def combined_research_search(
    query: str = Query(..., min_length=2, max_length=300),
    limit: int = Query(5, ge=1, le=20)
):

    pubmed_articles = []
    europe_articles = []

    provider_status = {
        "PubMed": "unavailable",
        "Europe PMC": "unavailable"
    }

    # -----------------------------------------------------
    # Search PubMed independently
    # -----------------------------------------------------

    try:
        pubmed_articles = search_pubmed(
            query=query,
            max_results=limit
        ) or []

        provider_status["PubMed"] = "success"

    except Exception:
        logger.exception("PubMed search failed")

    # -----------------------------------------------------
    # Search Europe PMC independently
    # -----------------------------------------------------

    try:
        europe_articles = search_europe_pmc(
            query=query,
            max_results=limit
        ) or []

        provider_status["Europe PMC"] = "success"

    except Exception:
        logger.exception("Europe PMC search failed")

    # -----------------------------------------------------
    # Combine and deduplicate results
    # -----------------------------------------------------

    combined_articles = deduplicate_articles(
        pubmed_articles + europe_articles
    )

    # -----------------------------------------------------
    # Handle both providers failing
    # -----------------------------------------------------

    if (
        provider_status["PubMed"] == "unavailable"
        and provider_status["Europe PMC"] == "unavailable"
    ):
        raise HTTPException(
            status_code=502,
            detail=(
                "Both PubMed and Europe PMC are currently "
                "unavailable. Please try again later."
            )
        )

    # -----------------------------------------------------
    # Return results
    # -----------------------------------------------------

    return {
        "query": query,
        "total": len(combined_articles),
        "providers": provider_status,
        "articles": combined_articles[:limit]
    }


# =========================================================
# AI RESEARCH SUMMARIZATION
# =========================================================

@router.post("/summarize")
def summarize_article(
    request: ResearchSummaryRequest,
    current_user=Depends(get_current_user)
):

    article = request.model_dump()

    try:
        result = summarize_research_article(article)

        return {
            "success": True,
            "summary": result
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except RuntimeError as exc:
        logger.exception("Research summarization failed")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate the research summary."
        )


# =========================================================
# RESEARCH ARTICLE CHATBOT
# =========================================================

@router.post("/ask")
def ask_research_question(
    request: ResearchChatRequest,
    current_user=Depends(get_current_user)
):

    article = {
        "title": request.title,
        "abstract": request.abstract,
        "source": request.source,
        "authors": request.authors,
        "journal": request.journal,
        "publication_year": request.publication_year,
        "pmid": request.pmid,
        "doi": request.doi,
        "url": request.url
    }

    try:
        result = answer_research_question(
            article=article,
            question=request.question,
            conversation_history=request.conversation_history
        )

        return {
            "success": True,
            "result": result
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except RuntimeError:
        logger.exception("Research chatbot failed")

        raise HTTPException(
            status_code=502,
            detail="Unable to answer the research question."
        )


# =========================================================
# PERSISTENT RESEARCH CONVERSATION APIs
# =========================================================


# 1. CREATE A RESEARCH CONVERSATION
@router.post("/conversations", status_code=201)
def create_research_conversation(
    request: ResearchConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    title = request.article_title.strip()
    abstract = request.article_abstract.strip()

    if not title or not abstract:
        raise HTTPException(
            status_code=400,
            detail="Article title and abstract are required"
        )

    conversation = ResearchConversation(
        user_id=current_user.id,
        article_title=title,
        article_abstract=abstract,
        source=request.source,
        pmid=request.pmid,
        doi=request.doi,
        journal=request.journal,
        publication_year=request.publication_year,
        article_url=request.article_url
    )

    try:
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return {
            "success": True,
            "conversation": serialize_research_conversation(conversation)
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not create research conversation"
        )


# 2. GET ALL CONVERSATIONS OF THE LOGGED-IN USER
@router.get("/conversations")
def get_research_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversations = db.scalars(
        select(ResearchConversation)
        .where(ResearchConversation.user_id == current_user.id)
        .order_by(
            ResearchConversation.updated_at.desc(),
            ResearchConversation.id.desc()
        )
    ).all()

    return {
        "success": True,
        "total": len(conversations),
        "conversations": [
            serialize_research_conversation(conversation)
            for conversation in conversations
        ]
    }


# 3. GET ONE CONVERSATION WITH ITS MESSAGES
@router.get("/conversations/{conversation_id}")
def get_research_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.scalar(
        select(ResearchConversation)
        .options(selectinload(ResearchConversation.messages))
        .where(
            ResearchConversation.id == conversation_id,
            ResearchConversation.user_id == current_user.id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Research conversation not found"
        )

    messages = sorted(
        conversation.messages,
        key=lambda message: message.id
    )

    return {
        "success": True,
        "conversation": serialize_research_conversation(conversation),
        "messages": [
            serialize_research_message(message)
            for message in messages
        ]
    }


# 4. SEND A MESSAGE AND SAVE THE USER + ASSISTANT MESSAGES
# @router.post("/conversations/{conversation_id}/messages")
# def send_research_message(
#     conversation_id: int,
#     request: ResearchMessageCreate,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     question = request.question.strip()

#     if not question:
#         raise HTTPException(
#             status_code=400,
#             detail="Question cannot be empty"
#         )

#     # Verify conversation ownership
#     conversation = db.scalar(
#         select(ResearchConversation).where(
#             ResearchConversation.id == conversation_id,
#             ResearchConversation.user_id == current_user.id
#         )
#     )

#     if conversation is None:
#         raise HTTPException(
#             status_code=404,
#             detail="Research conversation not found"
#         )

#     # Fetch the previous 10 messages in chronological order.
#     previous_messages = db.scalars(
#         select(ResearchMessage)
#         .where(ResearchMessage.conversation_id == conversation_id)
#         .order_by(ResearchMessage.id.desc())
#         .limit(10)
#     ).all()

#     previous_messages = list(reversed(previous_messages))

#     conversation_history = [
#         {
#             "role": message.role,
#             "content": message.content
#         }
#         for message in previous_messages
#     ]

#     # Reconstruct the article using the snapshot saved in MySQL.
#     article = {
#         "title": conversation.article_title,
#         "abstract": conversation.article_abstract,
#         "source": conversation.source,
#         "authors": [],
#         "journal": conversation.journal,
#         "publication_year": conversation.publication_year,
#         "pmid": conversation.pmid,
#         "doi": conversation.doi,
#         "url": conversation.article_url
#     }

#     # Call the existing Groq-powered research chat service.
#     try:
#         result = answer_research_question(
#             article=article,
#             question=question,
#             conversation_history=conversation_history
#         )

#     except ValueError as exc:
#         raise HTTPException(
#             status_code=400,
#             detail=str(exc)
#         )

#     except RuntimeError:
#         raise HTTPException(
#             status_code=502,
#             detail="Research assistant is currently unavailable"
#         )

#     # Save both messages only after a successful LLM response.
#     try:
#         user_message = ResearchMessage(
#             conversation_id=conversation.id,
#             role="user",
#             content=question
#         )

#         assistant_message = ResearchMessage(
#             conversation_id=conversation.id,
#             role="assistant",
#             content=result["answer"]
#         )

#         db.add_all([user_message, assistant_message])

#         conversation.updated_at = datetime.now()

#         db.commit()

#         db.refresh(user_message)
#         db.refresh(assistant_message)

#         return {
#             "success": True,
#             "conversation_id": conversation.id,
#             "user_message": serialize_research_message(user_message),
#             "assistant_message": serialize_research_message(
#                 assistant_message
#             ),
#             "result": result
#         }

#     except Exception:
#         db.rollback()
#         raise HTTPException(
#             status_code=500,
#             detail="Could not save research conversation messages"
#         )


@router.post("/conversations/{conversation_id}/messages")
def send_research_message(
    conversation_id: int,
    request: ResearchMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # 1. Verify conversation ownership
    conversation = db.scalar(
        select(ResearchConversation).where(
            ResearchConversation.id == conversation_id,
            ResearchConversation.user_id == current_user.id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Research conversation not found"
        )

    # 2. Fetch previous 10 messages in chronological order
    previous_messages = db.scalars(
        select(ResearchMessage)
        .where(ResearchMessage.conversation_id == conversation_id)
        .order_by(ResearchMessage.id.desc())
        .limit(10)
    ).all()

    previous_messages = list(reversed(previous_messages))

    conversation_history = [
        {
            "role": message.role,
            "content": message.content
        }
        for message in previous_messages
    ]

    # 3. Reconstruct article from the MySQL snapshot
    article = {
        "title": conversation.article_title,
        "abstract": conversation.article_abstract,
        "source": conversation.source,
        "authors": [],
        "journal": conversation.journal,
        "publication_year": conversation.publication_year,
        "pmid": conversation.pmid,
        "doi": conversation.doi,
        "url": conversation.article_url
    }

    # 4. Execute the LangGraph multi-agent workflow
    try:
        graph_result = research_graph.invoke({
            "article": article,
            "question": question,
            "conversation_history": conversation_history,
            "correction_attempts": 0,
            "errors": []
        })

    except LLMProvidersUnavailable as e:
        logger.error(
            "Both LLM providers unavailable for research conversation %s",
            conversation_id
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "AI research services are temporarily unavailable. "
                "Please try again later."
            )
        ) from e

    except Exception as e:
        logger.exception(
            "LangGraph research workflow failed for conversation %s",
            conversation_id
        )

        raise HTTPException(
            status_code=502,
            detail="Research assistant is currently unavailable"
        ) from e

    # 5. Check input validation errors
    validation_errors = graph_result.get("errors", [])

    if validation_errors:
        raise HTTPException(
            status_code=400,
            detail=validation_errors
        )

    # 6. Verify that the generated answer is grounded
    grounding = graph_result.get("grounding_result") or {}

    if grounding.get("grounded") is not True:
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "The generated answer could not be verified "
                    "against the article abstract."
                ),
                "unsupported_claims": grounding.get(
                    "unsupported_claims", []
                ),
                "correction_guidance": grounding.get(
                    "correction_guidance", []
                ),
                "verification_summary": grounding.get(
                    "verification_summary",
                    "Grounding verification did not approve the answer."
                )
            }
        )

    # 7. Extract the final research answer
    research_answer = graph_result.get("research_answer") or {}

    answer_text = research_answer.get("answer")

    if not isinstance(answer_text, str) or not answer_text.strip():
        logger.error(
            "LangGraph returned no usable answer for conversation %s",
            conversation_id
        )

        raise HTTPException(
            status_code=502,
            detail="Research assistant returned an invalid response"
        )

    # 8. Prepare API response
    result = {
        "article_title": article["title"],
        "answer": answer_text,
        "evidence_basis": research_answer.get("evidence_basis", ""),
        "limitations": research_answer.get("limitations", []),
        "grounding": grounding,
        "correction_attempts": graph_result.get(
            "correction_attempts", 0
        ),
        "source": article.get("source"),
        "pmid": article.get("pmid"),
        "doi": article.get("doi"),
        "url": article.get("url"),
        "answer_basis": "article_abstract"
    }

    # 9. Save messages only after successful grounding verification
    try:
        user_message = ResearchMessage(
            conversation_id=conversation.id,
            role="user",
            content=question
        )

        assistant_message = ResearchMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=answer_text
        )

        db.add_all([
            user_message,
            assistant_message
        ])

        conversation.updated_at = datetime.now()

        db.commit()

        db.refresh(user_message)
        db.refresh(assistant_message)

        return {
            "success": True,
            "conversation_id": conversation.id,
            "user_message": serialize_research_message(
                user_message
            ),
            "assistant_message": serialize_research_message(
                assistant_message
            ),
            "result": result
        }

    except Exception:
        db.rollback()

        logger.exception(
            "Could not save research messages for conversation %s",
            conversation_id
        )

        raise HTTPException(
            status_code=500,
            detail="Could not save research conversation messages"
        )



# 5. DELETE A RESEARCH CONVERSATION
@router.delete("/conversations/{conversation_id}")
def delete_research_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.scalar(
        select(ResearchConversation).where(
            ResearchConversation.id == conversation_id,
            ResearchConversation.user_id == current_user.id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Research conversation not found"
        )

    try:
        db.delete(conversation)
        db.commit()

        return {
            "success": True,
            "message": "Research conversation deleted successfully"
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not delete research conversation"
        )
