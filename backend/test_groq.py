
from app.core.groq_client import groq_client
from app.core.config import settings


response = groq_client.chat.completions.create(
    model=settings.GROQ_MODEL,
    messages=[
        {
            "role": "user",
            "content": "Explain what a hemoglobin blood test measures in two sentences."
        }
    ],
    temperature=0.2,
    max_completion_tokens=300
)

print(response.choices[0].message.content)
