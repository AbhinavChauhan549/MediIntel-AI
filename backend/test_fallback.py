from unittest.mock import Mock

from app.core.llm import FallbackLLM, gemini_llm


class RateLimitError(Exception):
    status_code = 429


# Simulate Groq rate limit
primary = Mock()
primary.invoke.side_effect = RateLimitError("Groq quota exhausted")

# Use the real Gemini model
fallback = FallbackLLM(
    primary=primary,
    backup=gemini_llm
)

response = fallback.invoke(
    "Explain Retrieval Augmented Generation in two sentences."
)

print("\nFallback response:")
print(response.content)

print("\nFallback test completed successfully!")