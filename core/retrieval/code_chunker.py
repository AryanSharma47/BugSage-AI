"""
Code Chunker — splits source files into overlapping chunks for FAISS indexing.
"""
import os
from pathlib import Path
from typing import List, Dict, Any


def chunk_file(filepath: str, chunk_size: int = 1500, overlap: int = 200) -> List[Dict[str, Any]]:
    """Read a file and split it into overlapping character-based chunks."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception:
        return []

    if not content.strip():
        return []

    chunks = []
    lines = content.splitlines(keepends=True)
    current = ""
    current_start_line = 1
    line_num = 1

    for line in lines:
        current += line
        if len(current) >= chunk_size:
            chunks.append({
                "text": current,
                "filepath": filepath,
                "start_line": current_start_line,
                "end_line": line_num,
            })
            # Keep overlap
            overlap_text = current[-overlap:] if len(current) > overlap else current
            # Find how many lines the overlap covers
            overlap_lines = overlap_text.count("\n")
            current_start_line = line_num - overlap_lines + 1
            current = overlap_text
        line_num += 1

    # Last chunk
    if current.strip():
        chunks.append({
            "text": current,
            "filepath": filepath,
            "start_line": current_start_line,
            "end_line": line_num - 1,
        })

    return chunks


def chunk_repo(repo_path: str, extensions: List[str] = None,
               chunk_size: int = 1500, overlap: int = 200) -> List[Dict[str, Any]]:
    """Walk an entire repo and return all chunks from all matching files."""
    if extensions is None:
        extensions = [".py", ".js", ".ts", ".java", ".go", ".cpp", ".c"]

    extensions_set = {ext.lower() for ext in extensions}
    all_chunks = []
    repo = Path(repo_path)

    # Directories to skip
    skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv",
                 "dist", "build", ".mypy_cache", ".pytest_cache",
                 "data", "faiss_index"}

    for root, dirs, files in os.walk(repo):
        # Prune directories in-place
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for fname in files:
            if Path(fname).suffix.lower() in extensions_set:
                fpath = os.path.join(root, fname)
                chunks = chunk_file(fpath, chunk_size=chunk_size, overlap=overlap)
                all_chunks.extend(chunks)

    return all_chunks
