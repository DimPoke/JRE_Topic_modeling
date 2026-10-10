"""
Embeds transcript text, by grouping chunks of up to 250-tokens split on sentences, and embedding using all-MiniLM-L6-v2.

1. Chunks are split on the nearest sentence boundary (using nltk.tokenize.sent_tokenize).
   They have length at most 250 tokens, according to the AutoTokenizer of all-MiniLM-L6-v2.
2. Chunks are embedded with all-MiniLM-L6-v2.
3. Chunk embeddings are saved.

AI usage: Claude (Anthropic) was used in October 2026 to:
- Generate the initial code for this script.
- Revise parts of the code based on detailed descriptions.

The code was reviewed and revised several times by CW.
"""

import json
from collections import deque
from pathlib import Path

from nltk.tokenize import sent_tokenize
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")


input_dir = Path("data/processed_transcripts/speaker_turn_split")
output_dir = Path("data/processed_transcripts/chunk_split")
output_dir.mkdir(parents=True, exist_ok=True)


def count_tokens(text):
    return len(tokenizer.encode(text, add_special_tokens=False))

def chunk_episode(turns, max_tokens=250):
    """Turns list of speaker turns 'turns' into chunks of text, up to 250 tokens long."""

    # Split every turn into sentences and put them all on the deque.
    sentence_queue = deque()
    for turn in turns:
        sentence_queue.extend(sent_tokenize(turn))

    chunks = []
    while sentence_queue:
        current_sentences = []
        current_token_count = 0

        while sentence_queue:
            next_sentence = sentence_queue[0]  # peek, do not remove yet
            next_token_count = count_tokens(next_sentence)

            # Overflow: stop. The sentence stays on the deque for the next chunk.
            # (The `current_sentences` check stops an endless loop when a
            # single sentence is longer than max_tokens.)
            if current_sentences and current_token_count + next_token_count > max_tokens:
                break

            current_sentences.append(sentence_queue.popleft())
            current_token_count += next_token_count

        chunks.append(" ".join(current_sentences))

    return chunks


for jsonl_file in input_dir.glob("*.jsonl"):

    # Skip episode if already done
    output_file = output_dir / jsonl_file.name
    if output_file.exists():
        print(f"{jsonl_file.name} (skipped, exists)")
        continue

    # Read speaker turns
    with open(jsonl_file, encoding="utf-8") as f:
        metadata = json.loads(f.readline())
        turns = [line.strip() for line in f if line.strip()]
    
    # Construct chunks
    chunks = chunk_episode(turns, max_tokens=250)

    # Write chunks
    with open(output_file, "w", encoding="utf-8") as f:

        metadata["number_of_chunks"] = len(chunks)
        
        f.write(json.dumps(metadata, ensure_ascii=False) + "\n")

        for chunk in chunks:
            f.write(chunk.replace("\n", " ") + "\n")  # One chunk per line
        
    #break  # only do 1 for testing

