"""
ASSIST OS — Smart Memory Engine: Chunker (Step 3)
Splits documents into semantically meaningful chunks for embedding.
Supports paragraph, sentence, sliding-window, and code-aware splitting.
"""
import re
from typing import Literal

ChunkStrategy = Literal["paragraph", "sentence", "sliding", "code"]


def chunk_text(
    text: str,
    strategy: ChunkStrategy = "paragraph",
    chunk_size: int = 512,
    overlap: int = 64,
) -> list[dict]:
    """
    Splits text into chunks using the specified strategy.

    Returns:
        List of dicts: {index, text, char_start, char_end, strategy}
    """
    raw_chunks: list[str] = []

    if strategy == "paragraph":
        raw_chunks = [c.strip() for c in re.split(r"\n\n+", text) if len(c.strip()) > 20]

    elif strategy == "sentence":
        sentences = re.split(r"(?<=[.!?])\s+", text)
        current = ""
        for sent in sentences:
            if len(current) + len(sent) < chunk_size:
                current += " " + sent
            else:
                if current.strip():
                    raw_chunks.append(current.strip())
                current = sent
        if current.strip():
            raw_chunks.append(current.strip())

    elif strategy == "sliding":
        words = text.split()
        step = chunk_size - overlap
        for i in range(0, len(words), step):
            chunk = " ".join(words[i : i + chunk_size])
            if chunk.strip():
                raw_chunks.append(chunk.strip())

    elif strategy == "code":
        # Split on function/class definitions for code files
        blocks = re.split(r"(?=\n(?:def |class |async def ))", text)
        raw_chunks = [b.strip() for b in blocks if len(b.strip()) > 10]

    # Filter and annotate
    result = []
    pos = 0
    for i, chunk in enumerate(raw_chunks):
        start = text.find(chunk, pos)
        end = start + len(chunk) if start != -1 else pos
        result.append({
            "index": i,
            "text": chunk,
            "char_start": max(start, 0),
            "char_end": end,
            "strategy": strategy,
            "token_estimate": len(chunk.split()),
        })
        pos = max(end, pos)

    return result


def chunk_file(filepath: str, strategy: ChunkStrategy = "paragraph") -> list[dict]:
    """Reads a file from disk and chunks its content."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    ext = filepath.rsplit(".", 1)[-1].lower()
    if ext in ("py", "js", "ts", "go", "java", "cpp", "c"):
        strategy = "code"
    return chunk_text(text, strategy=strategy)
