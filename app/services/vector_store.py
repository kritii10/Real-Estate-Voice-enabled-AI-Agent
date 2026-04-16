from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from app.core.config import CHROMA_DIR


EMBED_DIM = 128


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _hash_index(token: str) -> int:
    digest = hashlib.md5(token.encode("utf-8")).hexdigest()
    return int(digest, 16) % EMBED_DIM


def _embed_text(text: str) -> list[float]:
    vector = [0.0] * EMBED_DIM
    counts = Counter(_tokenize(text))
    for token, count in counts.items():
        vector[_hash_index(token)] += float(count)

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


class ChromaRetrievalStore:
    def __init__(self):
        self.available = False
        self.collection = None
        try:
            import chromadb
        except ImportError:
            return

        CHROMA_DIR.mkdir(exist_ok=True)
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self.collection = client.get_or_create_collection(name="real_estate_knowledge")
        self.available = True

    def build_index(self, documents: list[dict]):
        if not self.available or self.collection is None:
            return

        existing = self.collection.get(include=[])
        existing_ids = existing.get("ids", [])
        if existing_ids:
            self.collection.delete(ids=existing_ids)
        self.collection.add(
            ids=[doc["id"] for doc in documents],
            documents=[doc["text"] for doc in documents],
            metadatas=[doc["metadata"] for doc in documents],
            embeddings=[_embed_text(doc["text"]) for doc in documents],
        )

    def query(self, text: str, top_k: int = 6) -> list[dict]:
        if not self.available or self.collection is None:
            return []

        results = self.collection.query(
            query_embeddings=[_embed_text(text)],
            n_results=top_k,
        )
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]
        distances = results.get("distances", [[]])[0]

        hits = []
        for doc_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
            hit = {
                "id": doc_id,
                "text": document,
                "metadata": metadata or {},
                "distance": float(distance) if distance is not None else None,
            }
            hits.append(hit)
        return hits
