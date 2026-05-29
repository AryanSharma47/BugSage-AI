"""
FAISS Indexer — embeds code chunks and builds a searchable FAISS index.
"""
import json
import os
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Callable, Optional

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False

from core.retrieval.code_chunker import chunk_repo


class CodeIndexer:
    """Builds and persists a FAISS index of code chunks using sentence-transformers."""

    def __init__(self, index_dir: str = "data/faiss_index",
                 model_name: str = "all-MiniLM-L6-v2"):
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.model_name = model_name
        self._model: Optional[Any] = None
        self._index: Optional[Any] = None
        self._metadata: List[Dict] = []

        self._index_path = self.index_dir / "index.faiss"
        self._meta_path = self.index_dir / "metadata.json"
        self._info_path = self.index_dir / "info.json"

    def _get_model(self):
        if self._model is None:
            if not ST_AVAILABLE:
                raise ImportError("sentence-transformers not installed. Run: pip install sentence-transformers")
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def index_repo(self, repo_path: str, extensions: List[str] = None,
                   chunk_size: int = 1500, overlap: int = 200,
                   progress_callback: Optional[Callable[[int, int, str], None]] = None) -> Dict:
        """Chunk a repo, embed chunks, build FAISS index. Returns stats dict."""
        if not FAISS_AVAILABLE:
            raise ImportError("faiss-cpu not installed. Run: pip install faiss-cpu")

        # 1. Chunk repo
        if progress_callback:
            progress_callback(0, 100, "Chunking repository files...")
        chunks = chunk_repo(repo_path, extensions=extensions,
                            chunk_size=chunk_size, overlap=overlap)
        if not chunks:
            raise ValueError(f"No source files found in '{repo_path}'")

        # 2. Embed
        model = self._get_model()
        texts = [c["text"] for c in chunks]
        total = len(texts)

        if progress_callback:
            progress_callback(10, 100, f"Embedding {total} chunks...")

        batch_size = 64
        embeddings = []
        for i in range(0, total, batch_size):
            batch = texts[i:i + batch_size]
            embs = model.encode(batch, convert_to_numpy=True, show_progress_bar=False)
            embeddings.append(embs)
            if progress_callback:
                pct = 10 + int(80 * (i + len(batch)) / total)
                progress_callback(pct, 100, f"Embedded {i+len(batch)}/{total} chunks")

        embeddings_np = np.vstack(embeddings).astype("float32")
        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings_np)

        # 3. Build index
        dim = embeddings_np.shape[1]
        index = faiss.IndexFlatIP(dim)   # Inner product = cosine similarity on normalized vecs
        index.add(embeddings_np)

        # 4. Save
        faiss.write_index(index, str(self._index_path))
        with open(self._meta_path, "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False)

        info = {
            "repo_path": str(repo_path),
            "model": self.model_name,
            "num_chunks": total,
            "dimension": dim,
        }
        with open(self._info_path, "w") as f:
            json.dump(info, f, indent=2)

        self._index = index
        self._metadata = chunks

        if progress_callback:
            progress_callback(100, 100, f"Index built! {total} chunks indexed.")

        return info

    def load(self) -> bool:
        """Load a previously built index from disk. Returns True if successful."""
        if not FAISS_AVAILABLE:
            return False
        if not self._index_path.exists() or not self._meta_path.exists():
            return False
        try:
            self._index = faiss.read_index(str(self._index_path))
            with open(self._meta_path, encoding="utf-8") as f:
                self._metadata = json.load(f)
            return True
        except Exception:
            return False

    def is_built(self) -> bool:
        return self._index_path.exists() and self._meta_path.exists()

    def get_info(self) -> Optional[Dict]:
        if self._info_path.exists():
            with open(self._info_path) as f:
                return json.load(f)
        return None

    def search(self, query: str, top_k: int = 8) -> List[Dict]:
        """Search the index for chunks similar to query. Returns top_k results."""
        if self._index is None:
            if not self.load():
                raise RuntimeError("FAISS index not built. Go to Settings and index your repo first.")

        model = self._get_model()
        q_emb = model.encode([query], convert_to_numpy=True).astype("float32")
        faiss.normalize_L2(q_emb)

        scores, indices = self._index.search(q_emb, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            chunk = dict(self._metadata[idx])
            chunk["score"] = float(score)
            results.append(chunk)
        return results


# Singleton
_indexer: Optional[CodeIndexer] = None


def get_indexer(index_dir: str = "data/faiss_index",
                model_name: str = "all-MiniLM-L6-v2") -> CodeIndexer:
    global _indexer
    if _indexer is None:
        _indexer = CodeIndexer(index_dir=index_dir, model_name=model_name)
    return _indexer


if __name__ == "__main__":
    import yaml
    with open("config.yaml") as f:
        cfg = yaml.safe_load(f)

    def cb(cur, total, msg):
        print(f"[{cur}/{total}] {msg}")

    indexer = CodeIndexer(
        index_dir=cfg["faiss_index_dir"],
        model_name=cfg["retrieval"]["embedding_model"],
    )
    info = indexer.index_repo(
        repo_path=cfg["target_repo_path"],
        extensions=cfg["retrieval"]["extensions"],
        chunk_size=cfg["retrieval"]["chunk_size"],
        overlap=cfg["retrieval"]["chunk_overlap"],
        progress_callback=cb,
    )
    print("Done:", info)
