# JRE_Topic_modeling
This is a private repository of Group GlobalData for our project in the Data in the Wild course at ITU.

## Data
Data is shared in the data/ folder on the [drive](https://drive.google.com/drive/folders/1d2T2BTw8uGvmJZvqEHwoZiIE6eDzkXXO?usp=drive_link). To use it, download a copy of the folder into your local clone of this repository.

## Setting up packages
Let's use Python version 3.11, to make sure code runs the same for everyone.

### Windows

Install the Windows requirements file:

```bash
python -m pip install -r requirements.txt
```

### Intel macOS

On Intel macOS, install the platform lock file:

```bash
python -m pip install -r requirements-macos-intel.txt
```

## Repository walkthrough

- `src/`
  Contains the five numbered preprocessing scripts. The numbering indicates
  the order of the shared pipeline and its two analysis branches.
- `src/metrics.py`
  Provides topic-diversity and topic-coherence functions for comparing fitted
  models.
- `notebooks/BERTopic_speaker_turns.ipynb`
  Trains and explores a model in which each speaker turn is treated as a
  document.
- `notebooks/BERTopic_kaggle_gpu.ipynb`
  Trains and explores the chunk-level model in a Kaggle GPU environment.
- `notebooks/BERTopic_test.ipynb`
  Uses a smaller example dataset to test the BERTopic workflow and model
  configuration.
- `data/`
  Stores episode metadata and topics data, but not transcripts (due to copyright) or embeddings (due to large file sizes). 
  To recreate transcripts and embeddings needed to run BERTopic, see the processing workflow below.

- `requirements.txt`
  Contains the Windows Python environment packages.

- `requirements-macos-intel.txt`
  Contains the Python environment for Intel macOS.

### Processing workflow
Here are the dependencies for the data collection and processing steps:
  ```text
  Episode metadata
        |
        v
  1. Scrape transcripts -> 2. Merge speaker turns
                                    |
                    +---------------+---------------+
                    |                               |
                    v                               v
          3. Embed speaker turns          4. Create text chunks
                    |                               |
                    v                               v
        Speaker-turn BERTopic             5. Embed text chunks
                                                    |
                                                    v
                                          Chunk-level BERTopic
  ```
1. `1_scrape_spotify_transcripts.py` reads the episode list from
   `data/episode data/jre_episodes_clean.csv` and uses a Netscape HTTP Cookie File `env/cookies.txt` to
   retrieve transcripts from Spotify with a logged-in account. It saves one JSON file per episode in
   `data/raw_transcripts/`, including the episode metadata, transcript text,
   timestamps, and available speaker labels.
2. `2_merge_speaker_turns.py` combines consecutive transcript lines from the
   same speaker. Episodes without speaker labels are split into sentences. The
   processed documents are saved in
   `data/processed_transcripts/speaker_turn_split/`. Speaker labels determine
   turn boundaries, but the topic models analyze the text rather than speaker
   identity.
3. `3_get_speaker_turn_embeddings.py` represents each speaker turn as an
   embedding using `all-MiniLM-L6-v2`. The embeddings are saved as NumPy files
   in `data/embeddings/speaker_turn_embeddings/` and are used alongside the
   speaker-turn text in `BERTopic_speaker_turns.ipynb`.
4. `4_create_chunks.py` groups the processed transcript text into chunks of up
   to 250 tokens while keeping sentence boundaries intact. The chunk documents
   are saved in `data/processed_transcripts/chunk_split/`.
5. `5_get_chunk_embeddings.py` creates embeddings for the chunk documents and
   saves them in `data/embeddings/chunk_embeddings/` for use in
   `BERTopic_kaggle_gpu.ipynb`.

