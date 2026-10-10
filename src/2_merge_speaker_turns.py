"""
Processing transcripts to collect speaker turns for same speaker.

AI usage: Claude (Anthropic) was used in October 2026 to:
- Generate the initial code for this script

The code was reviewed and changed by CW.
"""
import json
from pathlib import Path

import nltk
from nltk.tokenize import sent_tokenize

nltk.download("punkt_tab", quiet=True)  # use "punkt" on nltk < 3.9

raw_dir = Path("data/raw_transcripts")
output_dir = Path("data/processed_transcripts/speaker_turn_split")
output_dir.mkdir(parents=True, exist_ok=True)


def cues_into_turns(cues):
    """
    Merges JSON list of cues (raw_transcripts) into list of turns (processed_transcripts).
    A cue starts a new turn only if it has a speaker label that differs from the current one.
    Unlabelled cues (None) continue the previous speakers turn.
    """
    turns = []
    current_speaker = None
    for cue in cues:
        speaker = cue["speaker"]
        text = cue["text"].strip()
        if not text:
            continue
        if speaker is None and turns:
            turns[-1]["text"] += " " + text
        elif turns and speaker == current_speaker:
            turns[-1]["text"] += " " + text
        else:
            turns.append({"speaker": speaker, "text": text})
            current_speaker = speaker

    return turns


def is_unlabelled(turns):
    """
    True if the episode has no speaker labels at all, 
    so merging produced one turn.
    """
    return len(turns) == 1 and turns[0]["speaker"] is None


def turns_into_sentences(turns):
    """
    Turn-splitting for unlabelled (monologue) episodes.
    Split the single turn into sentences.
    """
    return [
        {"speaker": None, "text": sentence}
        for sentence in sent_tokenize(turns[0]["text"])
        if sentence.strip()
    ]

def count_sentences(turns):
    """ Total number of sentences across all turns. """
    return sum(len(sent_tokenize(turn["text"])) for turn in turns)


for json_file in raw_dir.glob("*.json"):

    with open(json_file, encoding="utf-8") as f:
        data = json.load(f)

    turns = cues_into_turns(data["turns"])

    unlabelled = is_unlabelled(turns)

    if unlabelled:
        turns = turns_into_sentences(turns)

    output_file = output_dir / json_file.name.replace(".json", ".jsonl")  # puts file path in output_dir path

    with open(output_file, "w", encoding="utf-8") as f:
        metadata = {
                    "episode_id": data["episode_id"],
                    "episode_name": data["episode_name"],
                    "unlabelled": unlabelled,
                    "number_of_turns": len(turns),
                    "number_of_sentences": count_sentences(turns)
                    }
        f.write(json.dumps(metadata, ensure_ascii=False) + "\n")

        for turn in turns:
            line = turn["text"]
            #if turn["speaker"] is None:
            #    line = "(None) " + line
            f.write(line.replace("\n", " ") + "\n")

    unit = "sentences" if unlabelled else "turns"
    print(f"✓ {json_file.name} ({len(turns)} {unit})")


print(f"\nDone. Processed transcripts saved to {output_dir}")
