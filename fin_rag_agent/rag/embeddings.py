from __future__ import annotations

from typing import Sequence, Optional
import numpy as np
import hashlib
from tenacity import retry, stop_after_attempt, wait_random_exponential, RetryError

# Providers
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    import google.generativeai as genai
    from google.api_core.exceptions import ResourceExhausted
except ImportError:
    genai = None
    ResourceExhausted = None

from fin_rag_agent.utils import get_logger

logger = get_logger(__name__)

class EmbeddingClient:
    """
    Thin abstraction over the underlying embedding provider.

    Supports:
    - OpenAI (if model name implies it, e.g., starts with "text-embedding")
    - Google Gemini (if model name implies it, e.g., starts with "models/embedding")
    - Fallback Dummy
    """

    def __init__(self, model: str | None, api_key: str | None, api_base_url: str | None = None) -> None:
        self.model = model
        self.api_key = api_key
        self.api_base_url = api_base_url
        self.provider = None
        self.client = None
        self.dummy_dim = 1536  # Default for dummy

        if self.api_key and self.model:
            if "models/embedding" in self.model:
                self._init_gemini()
            elif "text-embedding" in self.model or OpenAI is not None:
                self._init_openai()
            else:
                logger.warning(f"Model {self.model} not recognized or library missing. Fallback to dummy.")
        else:
            logger.warning("No Embedding API Key configured. Using deterministic DUMMY embeddings.")

    def _init_openai(self):
        if OpenAI is None:
            logger.warning("OpenAI library not installed. Falling back to dummy.")
            return
        logger.info(f"Initializing OpenAI Embedding Client with model {self.model}")
        self.client = OpenAI(api_key=self.api_key, base_url=self.api_base_url)
        self.provider = "openai"

    def _init_gemini(self):
        if genai is None:
            logger.warning("Google GenerativeAI library not installed. Falling back to dummy.")
            return
        logger.info(f"Initializing Google Gemini Embedding Client with model {self.model}")
        genai.configure(api_key=self.api_key)
        self.provider = "gemini"
        # self.dummy_dim = 768  # usually 768 for embedding-001

    def embed_text(self, text: str) -> list[float]:
        """
        Return a 1D embedding vector for a single piece of text.
        """
        return self.embed_many([text])[0]

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        """
        Return embeddings for multiple texts.
        Wraps provider calls to handle failures gracefully by falling back to dummy.
        """
        if not texts:
            return []

        try:
            if self.provider == "openai":
                return self._embed_openai(texts)
            elif self.provider == "gemini":
                return self._embed_gemini(texts)
            else:
                return self._embed_dummy(texts)
        except (RetryError, Exception) as e:
            # If we caught an exception here, it means retries failed or it was a fatal error.
            # Check for ResourceExhausted specifically if possible, or just generic fallback.
            is_quota_error = False
            if ResourceExhausted and isinstance(e, RetryError):
                # Try to inspect the last exception
                if isinstance(e.last_attempt.exception(), ResourceExhausted):
                    is_quota_error = True
            
            if is_quota_error or (ResourceExhausted and isinstance(e, ResourceExhausted)):
                 logger.error("Google Gemini Quota Exceeded (429). Switching to DUMMY embeddings for remainder of session.")
                 self.provider = None # Disable provider to avoid future hits
            else:
                 logger.error(f"Embedding provider failed after retries: {e}. Falling back to DUMMY for this batch.")
            
            return self._embed_dummy(texts)

    @retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(3))
    def _embed_openai(self, texts: Sequence[str]) -> list[list[float]]:
        """Call OpenAI embedding API."""
        try:
            clean_texts = [t.replace("\n", " ") for t in texts]
            response = self.client.embeddings.create(input=clean_texts, model=self.model)
            return [data.embedding for data in response.data]
        except Exception as e:
            logger.error(f"OpenAI Embedding failed: {e}")
            raise e

    @retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(3))
    def _embed_gemini(self, texts: Sequence[str]) -> list[list[float]]:
        """Call Google Gemini embedding API."""
        try:
            # Gemini batch embedding requires strict list format
            # embedding-001 supports batch
            clean_texts = [t.replace("\n", " ") for t in texts]
            result = genai.embed_content(
                model=self.model,
                content=clean_texts,
                task_type="retrieval_document"
            )
            # Result is typically dict with 'embedding' key which is list of lists
            return result['embedding']
        except Exception as e:
            # Allow retry to handle transient errors, but ResourceExhausted will be retried
            # until count limits, then raised as RetryError, caught by embed_many.
            logger.error(f"Gemini Embedding failed: {e}")
            raise e

    def _embed_dummy(self, texts: Sequence[str]) -> list[list[float]]:
        """Deterministic dummy embedding."""
        embeddings = []
        for text in texts:
            hash_digest = hashlib.md5(text.encode("utf-8")).hexdigest()
            seed = int(hash_digest[:8], 16)
            rng = np.random.default_rng(seed)
            
            vec = rng.random(self.dummy_dim)
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            embeddings.append(vec.tolist())
        return embeddings
