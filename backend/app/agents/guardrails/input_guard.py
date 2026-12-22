
from app.agents.state import ResearchState


def validate_research_input(state: ResearchState) -> dict:

    errors = []

    question = state.get("question")
    article = state.get("article")

    if not isinstance(question, str) or not question.strip():
        errors.append("Research question cannot be empty.")

    elif len(question) > 3000:
        errors.append("Research question exceeds 3000 characters.")

    if not isinstance(article, dict):
        errors.append("Article information must be provided.")

    else:
        title = article.get("title")
        abstract = article.get("abstract")

        if not isinstance(title, str) or not title.strip():
            errors.append("Article title is required.")

        if not isinstance(abstract, str) or not abstract.strip():
            errors.append("Article abstract is required.")

        elif len(abstract) > 15000:
            errors.append("Article abstract exceeds 15000 characters.")

    return {
        "errors": errors
    }
