
from sentence_transformers import SentenceTransformer

# Load the embedding model once when the module is imported.
_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def generate_embedding(text: str) -> list[float]:
    """Convert text into a numerical embedding vector."""
    embedding = _model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for multiple text chunks."""
    embeddings = _model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=32
    )

    return embeddings.tolist()
