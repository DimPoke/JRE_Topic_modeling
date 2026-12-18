# JRE_Topic_modeling
This is the repository producing the results of the *Modeling topics in the Joe Rogan Experience podcast* report.
It was built by Andreea Rosu, Christian Weidemann, Dmytro Stavnychyi, László István Sáray and Quratulain Aziz for the course *Data in the Wild* at the IT-University of Copenhagen.

## Setting up packages
The following package requirements assume Python version 3.11.

### Windows
Install the Windows Python package requirements file:

```bash
python -m pip install -r requirements.txt
```

### Intel macOS
On Intel macOS, install the platform lock file:

```bash
python -m pip install -r requirements-macos-intel.txt
```

## Repository walkthrough

### Data
- `data/`
  Stores episode metadata and topics data, but not transcripts (due to copyright) or embeddings (due to large file sizes). 
  To recreate transcripts and embeddings needed to run BERTopic, see the processing workflow below.

### Data collection and processing
- `src/`
  Contains the five numbered preprocessing scripts. The numbering indicates
  the order of the shared pipeline and its two analysis branches.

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

### Topic modeling

The 'notebooks/' folder contains topic modeling experiments:
- `notebooks/BERTopic_test.ipynb`
  Uses a smaller example dataset to test the BERTopic workflow and model
  configuration.
- `notebooks/BERTopic_speaker_turns.ipynb`
  Trains and explores a model in which each speaker turn is treated as a
  document.
- `notebooks/bert-topic_hyperparameter_testing.ipynb`
  Grid search over UMAP and HDBSCAN hyperparameters (`n_neighbors`, `n_components`, `min_samples`, `min_cluster_size`), done on Kaggle GPUs. Saves one model per setting.
- `notebooks/chunks_model_evaluation.ipynb`
  Compares the chunk-based models with the same metrics, to pick the final model and save it.
- `notebooks/hierarchical_topics.ipynb`
  Builds a topic hierarchy for the final model, visualizes it, merges topics below a distance threshold and fine-tunes topic words with KeyBERT.
- `notebooks/topic_dates.ipynb`
  Links each topic to the release dates of the episodes its chunks come from, and plots topics over time.
- `src/metrics.py`
  Provides topic-diversity and topic-coherence functions for comparing fitted
  models.





