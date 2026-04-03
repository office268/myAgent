"""ChromaDB-backed semantic deduplication using multilingual Hebrew embeddings.

Uses EphemeralClient (in-memory) — embeddings are scoped to a single process/run.
This is intentional: each run starts fresh so prompt changes can be compared cleanly.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.utils import embedding_functions

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.lead import Lead

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "leads_embeddings"
_EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"

# HuggingFace cache dir — persistent across deploys if HF_HOME is set to a Volume
_HF_HOME = os.environ.get("HF_HOME", os.path.expanduser("~/.cache/huggingface"))


def ensure_model_downloaded(force: bool = False) -> bool:
    """
    Ensure the sentence-transformers model is present in the cache.

    Called at app startup and via /api/admin/model/refresh.
    Returns True if a download was performed, False if the model was already cached.
    """
    cache_dir = Path(_HF_HOME) / "hub"
    model_slug = "models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2"
    model_exists = (cache_dir / model_slug).exists() and any((cache_dir / model_slug).iterdir())

    if model_exists and not force:
        logger.info("Embedding model already cached at %s", cache_dir / model_slug)
        return False

    action = "Re-downloading" if (model_exists and force) else "Downloading"
    logger.info("%s embedding model '%s' to %s ...", action, _EMBEDDING_MODEL, _HF_HOME)
    from sentence_transformers import SentenceTransformer
    SentenceTransformer(_EMBEDDING_MODEL, cache_folder=str(cache_dir))
    logger.info("Embedding model download complete.")
    return True


class VectorStore:
    def __init__(self, persist_dir: Optional[str] = None):
        # EphemeralClient: in-memory only, no disk persistence.
        # Dedup is still active within a single run (prevents intra-run duplicates).
        self._available = False
        try:
            self._client = chromadb.EphemeralClient()
            self._ef = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=_EMBEDDING_MODEL
            )
            self._collection = self._client.get_or_create_collection(
                name=_COLLECTION_NAME,
                embedding_function=self._ef,
                metadata={"hnsw:space": "cosine"},
            )
            self._available = True
        except Exception as exc:
            logger.warning(
                "VectorStore: embedding model unavailable (%s). "
                "Semantic dedup (Stage 3) disabled — Stages 1 & 2 (phone/content hash) still active.",
                exc,
            )

    # ------------------------------------------------------------------ #
    # Dedup (Stage 3 — semantic soft dedup)
    # ------------------------------------------------------------------ #

    def is_near_duplicate(
        self,
        lead: Lead,
        threshold: Optional[float] = None,
    ) -> bool:
        """Return True if a semantically similar lead already exists.
        Returns False (no dedup) if the embedding model is unavailable."""
        if not self._available:
            return False
        thr = threshold or settings.dedup_similarity_threshold
        text = lead.to_embedding_text()
        if not text.strip():
            return False
        try:
            results = self._collection.query(
                query_texts=[text],
                n_results=3,
                include=["distances"],
            )
            distances = results.get("distances", [[]])[0]
            # ChromaDB cosine distance: 0 = identical, 1 = orthogonal
            # Convert to similarity: sim = 1 - distance
            return any((1.0 - d) >= thr for d in distances)
        except Exception:
            return False

    # ------------------------------------------------------------------ #
    # Write
    # ------------------------------------------------------------------ #

    def add(self, lead: Lead) -> str:
        """Add lead embedding. Returns the embedding_id. No-op if model unavailable."""
        if not self._available:
            return lead.id
        doc_id = lead.id
        text = lead.to_embedding_text()
        if not text.strip():
            return doc_id
        self._collection.upsert(
            ids=[doc_id],
            documents=[text],
            metadatas=[{
                "run_id": lead.run_id,
                "source_platform": lead.source_platform,
                "score": str(lead.score),
            }],
        )
        return doc_id

    def add_batch(self, leads: list[Lead]) -> None:
        """No-op if model unavailable."""
        if not self._available:
            return
        ids, docs, metas = [], [], []
        for lead in leads:
            text = lead.to_embedding_text()
            if text.strip():
                ids.append(lead.id)
                docs.append(text)
                metas.append({
                    "run_id": lead.run_id,
                    "source_platform": lead.source_platform,
                    "score": str(lead.score),
                })
        if ids:
            self._collection.upsert(ids=ids, documents=docs, metadatas=metas)

    # ------------------------------------------------------------------ #
    # Stats
    # ------------------------------------------------------------------ #

    def count(self) -> int:
        return self._collection.count() if self._available else 0
