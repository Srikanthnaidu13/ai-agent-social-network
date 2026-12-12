import math
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate semantic embeddings for a list of texts using Gemini."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from the .env file")

    client = genai.Client(api_key=api_key)

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=texts,
        config=types.EmbedContentConfig(
            task_type="SEMANTIC_SIMILARITY"
        )
    )

    return [embedding.values for embedding in response.embeddings]


def cosine_similarity(vector_a: list[float], vector_b: list[float]) -> float:
    """Calculate cosine similarity between two embedding vectors."""

    if len(vector_a) != len(vector_b):
        raise ValueError("Vectors must have the same dimensions")

    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def semantic_similarity(text_a: str, text_b: str) -> float:
    """Compare two texts based on their meaning."""

    if not text_a.strip() or not text_b.strip():
        return 0.0

    embeddings = generate_embeddings([text_a, text_b])

    return round(
        cosine_similarity(embeddings[0], embeddings[1]),
        3
    )
