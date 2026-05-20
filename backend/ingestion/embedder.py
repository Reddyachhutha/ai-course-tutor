import time
import logging
from typing import List, Dict, Any

from google.genai import types
from google.genai.errors import ClientError

from backend.config import settings
from backend.gemini_client import get_gemini_client, is_rate_limit_error

logger = logging.getLogger(__name__)


class Embedder:
    """
    Embedder using Google Gen AI SDK (gemini-embedding-001).
    Includes batch processing, exponential backoff retry logic, and error handling.
    """

    def __init__(self):
        try:
            self.client = get_gemini_client()
            self.model_name = settings.EMBEDDING_MODEL
            self.dimension = settings.EMBEDDING_DIMENSION
            print(f"Embedder ready: Gemini API ({self.model_name})")
        except Exception as e:
            logger.error(f"Failed to configure Gemini API: {str(e)}")
            raise RuntimeError("Failed to initialize Embedder with Gemini API key.") from e

    def _extract_embeddings(self, response) -> List[List[float]]:
        embeddings = getattr(response, "embeddings", None) or []
        vectors: List[List[float]] = []
        for item in embeddings:
            values = getattr(item, "values", None)
            if values is not None:
                vectors.append(list(values))
        return vectors

    def generate_embeddings(self, chunks: List[Dict[str, Any]], batch_size: int = 20) -> List[Dict[str, Any]]:
        if not chunks:
            logger.warning("No chunks to embed")
            return []

        total = len(chunks)
        valid_chunks = []
        for chunk in chunks:
            text = chunk.get("text", "").strip()
            if not text:
                logger.warning(f"Skipped empty chunk: {chunk.get('chunk_id', 'unknown')}")
                continue
            if len(text) > 1000:
                chunk["text"] = text[:1000]
                chunk["truncated"] = True
                logger.warning(f"Truncated long chunk: {chunk.get('chunk_id', 'unknown')}")
            valid_chunks.append(chunk)

        if not valid_chunks:
            return []

        total_valid = len(valid_chunks)
        num_batches = (total_valid + batch_size - 1) // batch_size
        success_count = 0

        print(f"Embedding {total_valid} chunks in {num_batches} batches via Gemini API")

        for b in range(num_batches):
            start = b * batch_size
            end = min((b + 1) * batch_size, total_valid)
            batch_chunks = valid_chunks[start:end]
            batch_texts = [c["text"] for c in batch_chunks]

            print(f"Embedding batch {b+1}/{num_batches} via Gemini API...")

            retries = 3
            backoff_delay = 5.0
            vectors = None

            for attempt in range(retries):
                try:
                    response = self.client.models.embed_content(
                        model=self.model_name,
                        contents=batch_texts,
                        config=types.EmbedContentConfig(
                            output_dimensionality=self.dimension,
                            task_type="RETRIEVAL_DOCUMENT",
                        ),
                    )
                    vectors = self._extract_embeddings(response)
                    break
                except ClientError as e:
                    if is_rate_limit_error(e) and attempt < retries - 1:
                        logger.warning(
                            f"Rate limit hit on batch {b+1} (Attempt {attempt+1}/{retries}). "
                            f"Waiting {backoff_delay}s..."
                        )
                        time.sleep(backoff_delay)
                        backoff_delay *= 2.0
                    else:
                        logger.error(f"API Error on batch {b+1}: {e}")
                        if attempt < retries - 1:
                            time.sleep(backoff_delay)
                            backoff_delay *= 2.0
                        else:
                            break
                except Exception as e:
                    logger.error(f"Unexpected error on batch {b+1}: {e}")
                    raise

            if not vectors:
                logger.error(f"Failed to generate embeddings for batch {b+1} after all retries.")
                continue

            for j, emb in enumerate(vectors):
                if len(emb) != self.dimension:
                    logger.error(f"Vector dimension mismatch! Expected {self.dimension}, got {len(emb)}")
                    continue
                batch_chunks[j]["embedding"] = emb
                success_count += 1

        print(f"Embedding complete: {success_count}/{total} chunks successfully embedded")
        return [c for c in valid_chunks if "embedding" in c]

    def embed_query(self, query: str) -> List[float]:
        if not query or not query.strip():
            raise ValueError("Query string cannot be empty")

        retries = 3
        backoff_delay = 3.0

        for attempt in range(retries):
            try:
                response = self.client.models.embed_content(
                    model=self.model_name,
                    contents=query,
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.dimension,
                        task_type="RETRIEVAL_QUERY",
                    ),
                )
                vectors = self._extract_embeddings(response)
                if not vectors:
                    raise ValueError("Embedding missing in response")
                embedding = vectors[0]
                if len(embedding) != self.dimension:
                    raise ValueError(
                        f"Vector dimension mismatch! Expected {self.dimension}, got {len(embedding)}"
                    )
                return embedding
            except ClientError as e:
                if is_rate_limit_error(e) and attempt < retries - 1:
                    logger.warning(
                        f"Rate limit hit on query (Attempt {attempt+1}/{retries}). "
                        f"Waiting {backoff_delay}s..."
                    )
                    time.sleep(backoff_delay)
                    backoff_delay *= 2.0
                elif attempt < retries - 1:
                    time.sleep(backoff_delay)
                    backoff_delay *= 2.0
                else:
                    raise RuntimeError("Failed to embed query after maximum retries.") from e

        raise RuntimeError("Failed to embed query after maximum retries.")
