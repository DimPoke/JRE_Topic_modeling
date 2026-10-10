"""
Getting embedding for each chunk of speaker turns with the sentence transformer all-MiniLM-L6-v2.

AI usage: Claude (Anthropic) was used in October 2026 to:
- Generate the initial code for this script

The code was reviewed and changed by CW.
"""

import json
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer


processed_dir = Path("data/processed_transcripts")
embeddings_dir = Path("data/chunk_embeddings")
embeddings_dir.mkdir(parents=True, exist_ok=True)

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
model = SentenceTransformer("all-MiniLM-L6-v2")


def split_long_turn(turn, max_tokens):
    """Split a single turn into pieces of at most max_tokens tokens."""
    token_ids = tokenizer.encode(turn, add_special_tokens=False)
    pieces = []
    for i in range(0, len(token_ids), max_tokens):
        piece_ids = token_ids[i : i + max_tokens]
        pieces.append(tokenizer.decode(piece_ids))
    return pieces


def chunk_turns(turns, max_tokens=256):
    """
    Pack a list of turn strings into chunks, each counted with the
    model's own tokenizer. A turn is never split across chunks unless
    the turn itself exceeds max_tokens, in which case it is split into
    its own full-size pieces first.
    """
    chunks = []
    current_turns = []
    current_tokens = 0

    def flush():
        if current_turns:
            chunks.append(" ".join(current_turns))

    for turn in turns:
        n_tokens = len(tokenizer.encode(turn, add_special_tokens=False))

        if n_tokens > max_tokens:
            flush()
            current_turns = []
            current_tokens = 0
            for piece in split_long_turn(turn, max_tokens):
                chunks.append(piece)
            continue

        if current_turns and current_tokens + n_tokens > max_tokens:
            flush()
            current_turns = []
            current_tokens = 0

        current_turns.append(turn)
        current_tokens += n_tokens

    flush()
    return chunks

for jsonl_file in processed_dir.glob("*.jsonl"):

    output_file = embeddings_dir / jsonl_file.name.replace(".jsonl", ".npy")
    if output_file.exists():
        print(f"{jsonl_file.name} (skipped, exists)")
        continue

    with open(jsonl_file, encoding="utf-8") as f:
        metadata = json.loads(f.readline())
        docs = [line.strip() for line in f]

    if not docs:
        continue

    embeddings = model.encode(docs, show_progress_bar=False)

    np.save(output_file, embeddings)

    print(f"DONE {jsonl_file.name} ({len(docs)} turns)")

print(f"\nDone. Embeddings saved to {embeddings_dir}")