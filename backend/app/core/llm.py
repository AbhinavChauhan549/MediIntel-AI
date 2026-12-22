import logging

from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings


logger = logging.getLogger(__name__)


class LLMProvidersUnavailable(Exception):
    """Raised when both LLM providers are unavailable."""


def is_retryable_provider_error(error: Exception) -> bool:
    """
    Switch providers only for rate limits and temporary
    provider/network failures.
    """

    status_code = getattr(error, "status_code", None)

    if status_code is None:
        response = getattr(error, "response", None)
        status_code = getattr(response, "status_code", None)

    if status_code == 429:
        return True

    if status_code in (500, 502, 503, 504):
        return True

    error_name = error.__class__.__name__.lower()

    retryable_names = (
        "ratelimit",
        "timeout",
        "connection",
        "serviceunavailable",
        "internalserver",
    )

    return any(name in error_name for name in retryable_names)


class FallbackLLM:

    def __init__(self, primary, backup=None):

        self.primary = primary
        self.backup = backup
    def with_structured_output(self, schema, **kwargs):
        """
        Apply structured output to both providers and preserve
        automatic fallback when the primary provider fails.
        """

        primary_structured = self.primary.with_structured_output(
            schema,
            **kwargs
        )

        backup_structured = None

        if self.backup is not None:
            backup_structured = self.backup.with_structured_output(
                schema,
                **kwargs
            )

        return FallbackLLM(
            primary=primary_structured,
            backup=backup_structured
        )
    def invoke(self, messages, *args, **kwargs):

        try:
            response = self.primary.invoke(
                messages,
                *args,
                **kwargs
            )

            logger.info("LLM response generated using Groq.")

            return response

        except Exception as primary_error:

            if not is_retryable_provider_error(primary_error):
                raise

            if self.backup is None:
                raise LLMProvidersUnavailable(
                    "Groq is unavailable and Gemini is not configured."
                ) from primary_error

            logger.warning(
                "Primary LLM unavailable (%s). Switching to Gemini.",
                primary_error.__class__.__name__
            )

        try:
            response = self.backup.invoke(
                messages,
                *args,
                **kwargs
            )

            logger.info("LLM response generated using Gemini fallback.")

            return response

        except Exception as backup_error:

            logger.exception("Both LLM providers failed.")

            raise LLMProvidersUnavailable(
                "Both Groq and Gemini are currently unavailable."
            ) from backup_error


# Primary provider
groq_llm = ChatGroq(
    model=settings.GROQ_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0,
    max_retries=0
)

# Backup provider
gemini_llm = None

if settings.GOOGLE_API_KEY:

    gemini_llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        max_retries=0
    )


# Shared model used throughout MediIntel
llm = FallbackLLM(
    primary=groq_llm,
    backup=gemini_llm
)
