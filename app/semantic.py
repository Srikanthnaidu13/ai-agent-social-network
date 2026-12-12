import math
import os
import threading
import time
from collections import OrderedDict

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

CACHE_MAX_SIZE = 1000
MAX_RETRIES = 3

_embedding_cache = OrderedDict()
_cache_lock = threading.Lock()


def is_retryable_error(error: Exception) -> bool:
    """Identify temporary API and network errors that can be retried."""

    status_code = getattr(error, "status_code", None)

    if status_code is None:
        status_code = getattr(error, "code", None)

    if status_code is None:
        response = getattr(error, "response", None)
        status_code = getattr(response, "status_code", None)

    if status_code is not None:
        try:
            status_code = int(status_code)
            return status_code == 429 or 500 <= status_code < 600
        except (TypeError, ValueError):
            pass

    retryable_network_errors = {
        "ConnectionError",
        "ConnectError",
        "Timeout",
        "TimeoutException",
        "ReadTimeout",
        "ConnectTimeout",
    }

    return type(error).__name__ in retryable_network_errors


def embed_with_retries(client, texts: list[str]):
    """Call Gemini with exponential backoff for temporary failures."""

    for attempt in range(MAX_RETRIES + 1):
        try:
            return client.models.embed_content(
                model="gemini-embedding-001",
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type="SEMANTIC_SIMILARITY"
                )
            )

        except Exception as error:
            if (
                attempt == MAX_RETRIES
                or not is_retryable_error(error)
            ):
                raise

            delay = 2 ** attempt

            print(
                f"Temporary Gemini API error. "
                f"Retrying in {delay} seconds "
                f"({attempt + 1}/{MAX_RETRIES})..."
            )

            time.sleep(delay)


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate and cache semantic embeddings using Gemini."""

    if not texts:
        return []

    with _cache_lock:
        missing_texts = list(dict.fromkeys(
            text for text in texts
            if text not in _embedding_cache
        ))

        if missing_texts:
            api_key = os.getenv("GEMINI_API_KEY")

            if not api_key:
                raise ValueError(
                    "GEMINI_API_KEY is missing from the .env file"
                )

            client = genai.Client(api_key=api_key)

            response = embed_with_retries(client, missing_texts)

            for text, embedding in zip(
                missing_texts,
                response.embeddings
            ):
                _embedding_cache[text] = embedding.values
                _embedding_cache.move_to_end(text)

                while len(_embedding_cache) > CACHE_MAX_SIZE:
                    _embedding_cache.popitem(last=False)

        results = []

        for text in texts:
            _embedding_cache.move_to_end(text)
            results.append(list(_embedding_cache[text]))

        return results


def clear_embedding_cache():
    """Clear all cached embeddings."""

    with _cache_lock:
        _embedding_cache.clear()


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float]
) -> float:
    """Calculate cosine similarity between two embedding vectors."""

    if len(vector_a) != len(vector_b):
        raise ValueError("Vectors must have the same dimensions")

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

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
