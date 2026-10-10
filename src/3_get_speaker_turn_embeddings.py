"""
Getting embedding for each speaker turn with the sentence transformer all-MiniLM-L6-v2.

AI usage: Claude (Anthropic) was used in October 2026 to:
- Generate the initial code for this script

The code was reviewed and changed by CW.
"""

import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

processed_dir = Path("data/processed_transcripts/speaker_turn_split")
embeddings_dir = Path("data/embeddings/speaker_turn_embeddings")
embeddings_dir.mkdir(parents=True, exist_ok=True)

model = SentenceTransformer("all-MiniLM-L6-v2")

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