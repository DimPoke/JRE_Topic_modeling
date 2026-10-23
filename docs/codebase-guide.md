# Codebase guide

This guide explains the code currently in the repository. 

## 1. Project purpose

The project studies topics in Joe Rogan Experience podcast transcripts. The
code currently supports three main tasks:

1. Collect transcripts and speaker labels from Spotify.
2. Turn transcript cues into analysis units, either speaker turns or
   token-limited chunks.
3. Create semantic embeddings and experiment with BERTopic topic models.


## 2. Pipeline overview

```mermaid
flowchart LR
    A[Episode metadata CSV] --> B[1. Scrape Spotify transcripts]
    C[Spotify cookies] --> B
    B --> D[Raw transcript JSON]
    D --> E[2. Merge speaker turns]
    E --> F[Speaker-turn text files]
    F --> G[3. Speaker-turn embeddings]
    F --> H[4. Create token-limited chunks]
    H --> I[Chunk text files]
    I --> J[5. Chunk embeddings]
    K[Example transcript text] --> L[BERTopic notebooks]
    L --> M[Topic model and visualizations]
    M --> N[Topic diversity and coherence]
```

The numbered scripts form one pipeline. The notebooks are currently a separate
experimental path: they read an example text file and recompute embeddings
instead of loading the processed files or `.npy` arrays produced by the
numbered scripts.

## 3. Repository layout

```text
.
├── src/
│   ├── 1_scrape_spotify_transcripts.py
│   ├── 2_merge_speaker_turns.py
│   ├── 3_get_speaker_turn_embeddings.py
│   ├── 4_create_chunks.py
│   ├── 5_get_chunk_embeddings.py
│   └── metrics.py
├── notebooks/
│   ├── BERTopic_test.ipynb
│   └── BERTopic_speaker_turns.ipynb
├── docs/
├── requirements/
├── figures/
└── README.md
```


## 4. Running the code

### 4.1 Working directory

Run all commands from the repository root:

```bash
python src/1_scrape_spotify_transcripts.py
```

This matters because paths such as `data/raw_transcripts` are relative to the
current working directory, not to the script file. Running a script from inside
`src/` would make it search for `src/data/...`, which is not the intended
location.

### 4.2 Intended execution order

After installing the dependencies and adding the required data:

```bash
python src/1_scrape_spotify_transcripts.py
python src/2_merge_speaker_turns.py
python src/3_get_speaker_turn_embeddings.py
python src/4_create_chunks.py
python src/5_get_chunk_embeddings.py
```

Scripts 3 and 4 both read the output of script 2, so they are independent
branches after preprocessing. Script 5 depends on script 4.

The first use of NLTK, Transformers, Sentence Transformers, or ONNX may download
tokenizer or model files. An internet connection is therefore needed during
initial setup even if transcript data is already local.

### 4.3 Current execution style

The scripts execute their work at module level. They do not currently use a
`main()` function, a `if __name__ == "__main__"` guard, or command-line
arguments. Consequently, importing most of these files also creates output
directories, loads models, or processes data. Treat them as executable scripts,
not as reusable modules.

## 5. Data flow and file formats

### 5.1 Inputs required before scraping

Script 1 expects:

```text
data/episode data/jre_episodes_clean.csv
env/cookies.txt
```

The CSV must contain an `id` column. A `name` column is optional, although it is
used to make readable filenames. The cookies file is authentication material
used by `SpotifyClient`; it is ignored by Git and must never be committed.

### 5.2 Raw transcript JSON

Each scraped episode is written to `data/raw_transcripts/` as one JSON file.
The structure is:

```json
{
  "episode_id": "spotify-episode-id",
  "episode_name": "Episode title",
  "language": "en",
  "is_auto_generated": true,
  "turns": [
    {
      "speaker": "Speaker label or null",
      "start_ms": 12345,
      "text": "Transcript cue text"
    }
  ]
}
```

A raw `turns` entry is closer to a transcript cue than a complete conversational
turn. Consecutive cues can belong to the same speaker; script 2 merges them.

### 5.3 Processed transcript files

Script 2 writes files to:

```text
data/processed_transcripts/speaker_turn_split/*.jsonl
```

Despite the `.jsonl` extension, these are not conventional JSON Lines files.
Their format is:

1. first line: a JSON metadata object;
2. every later line: plain transcript text, one speaker turn or sentence per
   line.

Example:

```text
{"episode_id": "abc", "episode_name": "Example", "unlabelled": false, "number_of_turns": 2, "number_of_sentences": 4}
First merged speaker turn.
Second merged speaker turn.
```

The speaker names are not written to the processed file. The code preserves the
speaker-based boundaries, but it discards speaker identity when saving. This is
important if the research later needs host/guest comparisons, interaction
analysis, or attribution of topics to speakers.

### 5.4 Chunk files

Script 4 writes the same metadata-plus-text format to:

```text
data/processed_transcripts/chunk_split/*.jsonl
```

It adds `number_of_chunks` to the metadata. Each later line contains one chunk.
The filename remains the same as the corresponding processed episode file.

### 5.5 Embedding arrays

Scripts 3 and 5 save NumPy arrays:

```text
data/embeddings/speaker_turn_embeddings/*.npy
data/embeddings/chunk_embeddings/*.npy
```

If an input file contains `n` text lines, its embedding array has `n` rows. Row
`i` corresponds to text line `i` after the metadata line. The second dimension
is determined by the embedding model; `all-MiniLM-L6-v2` normally produces 384
values per text.

The `.npy` files do not include the episode metadata or source text. Alignment
depends on the common basename and row order, so input text files and embedding
files should be kept together and regenerated together.

## 6. Script-by-script explanation

### 6.1 `1_scrape_spotify_transcripts.py`

Source: [`src/1_scrape_spotify_transcripts.py`](../src/1_scrape_spotify_transcripts.py)

#### Purpose

Fetch transcript cues for every episode listed in the metadata CSV and save a
local JSON record for each episode.

#### What it does

1. Creates `data/raw_transcripts/` if it does not exist.
2. replaces `spotify_scraper.api.transcripts.decode_envelope` with `_spy()`.
3. `_spy()` stores the undecoded response body in the global `raw_body`
   dictionary and then calls the original decoder.
4. reads every CSV row with `csv.DictReader`;
5. opens a `SpotifyClient` using `env/cookies.txt`;
6. requests each episode transcript;
7. walks through the captured response sections, updating the active speaker
   when a section contains a title and collecting sentence text otherwise;
8. writes episode metadata and cues to JSON.

#### Filename behavior

The episode name is sanitized by keeping letters, digits, spaces, hyphens, and
underscores. It is truncated to 100 characters and combined with the Spotify
episode ID. Existing output files are skipped, making repeated runs resumable.

#### Error behavior

Exceptions are printed per episode and processing continues with the next
episode. This is convenient for long scraping runs, but the script does not
retry failures or write a structured failure log. The final message can
therefore say that processing is done even when some episodes failed.

#### Important limitations

- The `_spy()` monkey patch depends on an internal implementation detail of
  `spotify_scraper`. A library upgrade can break it even if the public API does
  not change.
- `raw_body` is global and contains only the most recently captured response.
- The sleep interval is 0.01 seconds. This is not a robust rate-limit strategy;
  service limits and terms of use should be checked before large runs.
- The script requires working Spotify cookies and network access.
- Existing files are trusted without validation. A partial or corrupt JSON file
  would also be skipped.

### 6.2 `2_merge_speaker_turns.py`

Source: [`src/2_merge_speaker_turns.py`](../src/2_merge_speaker_turns.py)

#### Purpose

Turn short transcript cues into larger textual units suitable for embedding and
topic modeling.

#### NLTK setup

At startup, the script downloads the `punkt_tab` sentence-tokenization resource
with `nltk.download(..., quiet=True)`. This can require network access on the
first run and modifies the user's local NLTK data cache.

#### `cues_into_turns(cues)`

This function processes cues in order:

- empty text is ignored;
- an unlabeled cue continues the previous turn when a previous turn exists;
- a cue with the same speaker as the current speaker is appended to the current
  turn;
- a different speaker starts a new turn.

The result is a list of dictionaries containing `speaker` and merged `text`.

#### `is_unlabelled(turns)`

An episode is treated as fully unlabeled when merging results in exactly one
turn whose speaker is `None`. This matches the way consecutive unlabeled cues
are merged by `cues_into_turns()`.

#### `turns_into_sentences(turns)`

For a fully unlabeled episode, one episode-long turn would be too coarse for
most text analysis. The function therefore uses NLTK to split it into sentences
and represents every sentence as a turn with `speaker=None`.

#### `count_sentences(turns)`

The function tokenizes every final turn again and sums the number of sentences.
This produces descriptive metadata, not a value used later in the pipeline.

#### Output behavior

Every raw JSON file is processed and its output file is overwritten. Unlike
scripts 1, 3, 4, and 5, this script does not skip existing outputs.

#### Research interpretation

The unit of analysis differs by episode:

- labeled dialogue uses speaker turns;
- entirely unlabeled episodes use individual sentences.

This makes the data usable, but it also introduces heterogeneous units. A
speaker turn can contain many sentences, while an unlabeled unit contains one.
Topic-model comparisons should acknowledge this difference.

### 6.3 `3_get_speaker_turn_embeddings.py`

Source: [`src/3_get_speaker_turn_embeddings.py`](../src/3_get_speaker_turn_embeddings.py)

#### Purpose

Encode each processed speaker turn or fallback sentence as a semantic vector.

#### What it does

1. Loads `sentence-transformers/all-MiniLM-L6-v2`.
2. reads the first line of each processed file as JSON metadata;
3. reads every remaining line as one document;
4. calls `model.encode(docs)`;
5. saves the resulting matrix with `numpy.save()`.

The metadata variable is parsed but not used. Parsing it still checks that the
first line is valid JSON.

#### Skip behavior

If the target `.npy` file already exists, the episode is skipped. After changing
preprocessing, model settings, or input data, old embedding files must therefore
be removed or written to a new output directory before rerunning.

#### Model interpretation

Sentence Transformers maps texts with similar meaning to nearby vectors. The
model is small enough for local use and provides a useful baseline, but its
training data and general-purpose objective may not represent podcast language,
specialized vocabulary, irony, or long conversational context equally well.

### 6.4 `4_create_chunks.py`

Source: [`src/4_create_chunks.py`](../src/4_create_chunks.py)

#### Purpose

Create more uniform text units by grouping sentences into chunks with a target
maximum of 250 model tokens.

This script creates chunks only. Although its module docstring also mentions
embedding, embedding is performed by script 5.

#### Tokenizer

The script loads the tokenizer for `sentence-transformers/all-MiniLM-L6-v2`.
Using the embedding model's tokenizer is preferable to counting words because
the model processes subword tokens, not whitespace-separated words.

#### `count_tokens(text)`

This returns the number of tokenizer IDs without model-specific special tokens.
It is used to estimate whether another sentence fits in the current chunk.

#### `chunk_episode(turns, max_tokens=250)`

The algorithm is greedy:

1. split every input turn into sentences;
2. put the sentences into a queue in their original order;
3. keep adding sentences to the current chunk while the summed token count is
   at most 250;
4. start a new chunk when the next sentence would exceed the limit.

Order is preserved, and sentences are never intentionally split across chunks.

#### Edge cases

- A single sentence longer than 250 tokens is included by itself. Such a chunk
  exceeds the stated limit; this prevents an infinite loop but means 250 is not
  a strict maximum.
- Token counts are summed sentence by sentence. Tokenizing the final joined
  string can differ slightly because spaces and boundaries may be handled
  differently.
- The script uses NLTK sentence tokenization but does not download `punkt_tab`
  itself. Running script 2 first normally provides it.
- Existing chunk files are skipped, so changes to the chunking method do not
  update old results automatically.

#### Methodological importance

Chunk size changes the research object. Smaller chunks tend to be more focused
but provide less context; larger chunks preserve context but may mix topics.
The chosen 250-token threshold should be reported and ideally included in a
sensitivity analysis.

### 6.5 `5_get_chunk_embeddings.py`

Source: [`src/5_get_chunk_embeddings.py`](../src/5_get_chunk_embeddings.py)

#### Purpose

Create one semantic embedding for every chunk produced by script 4.

The logic is almost identical to script 3, with two differences:

- input comes from `chunk_split`;
- `SentenceTransformer` uses `backend="onnx"`.

ONNX Runtime is an alternative inference engine. It can make CPU inference more
portable or efficient, but it is also the reason the project needs the ONNX and
Optimum dependencies documented in the platform setup.

The completion message reports the number of “turns,” but the documents are
actually chunks. This is only a message-label issue; the saved row count is
correct.

As in script 3, existing `.npy` files are skipped and metadata is not embedded
in the array.

### 6.6 `metrics.py`

Source: [`src/metrics.py`](../src/metrics.py)

This file defines evaluation helpers. It does not run an evaluation by itself.

#### `topic_diversity(topic_model, top_n=10)`

For every non-outlier topic, the function takes its first `top_n` words. Topic
diversity is calculated as:

```text
number of unique top words / total number of top-word positions
```

A value near 1 means topics reuse few top words. A lower value means different
topics often receive the same representative words. High diversity is useful,
but it does not guarantee that topics are coherent or meaningful.

BERTopic topic `-1` is excluded because it represents documents HDBSCAN treated
as outliers. If the model contains no non-outlier topic words, the function
divides by zero; callers should check this case.

#### `topic_coherence(topic_model, documents)`

The function:

1. obtains the analyzer from BERTopic's fitted vectorizer;
2. tokenizes the documents with the same text rules used for topic
   representation;
3. builds a Gensim dictionary and bag-of-words corpus;
4. takes the first ten words from every non-outlier topic;
5. computes Gensim's `u_mass` coherence score.

Using the fitted analyzer is important because coherence should be evaluated on
the same tokenization, stop-word, and n-gram choices used by the model.

`u_mass` is fast and uses the supplied corpus. Its values are commonly negative
and should mainly be used for relative comparison under the same preprocessing
and dataset. The code comments mention `c_v` as a slower alternative that often
aligns better with human judgments.

#### Interpreting both metrics

Neither metric is sufficient on its own. A model can achieve diverse labels
that are incoherent, or coherent topics that repeat the same vocabulary. For a
master's project, combine these scores with qualitative inspection of topic
words, representative documents, outliers, and stability across random seeds or
data samples.

## 7. BERTopic notebooks

Sources:

- [`notebooks/BERTopic_test.ipynb`](../notebooks/BERTopic_test.ipynb)
- [`notebooks/BERTopic_speaker_turns.ipynb`](../notebooks/BERTopic_speaker_turns.ipynb)

The two notebook files are currently byte-for-byte identical. Their different
names suggest that they may be intended for different experiments later, but at
present they implement the same example workflow.

### 7.1 Input preparation

The notebooks read:

```text
data/example_data/ep2554.txt
```

Each nonempty line without a colon becomes a document. The condition
`":" in line` is intended to remove timestamps, but it removes every line
containing a colon, including ordinary text containing a colon.

An optional sentence-splitting block exists but is commented out. With the
current active code, the analytical units are the remaining input lines,
described in the notebook as paragraphs.

### 7.2 Embeddings

`SentenceTransformer("all-MiniLM-L6-v2")` encodes all documents before
BERTopic training. Passing precomputed embeddings to `fit_transform()` avoids
computing them twice and makes it possible to reuse them across model variants.

### 7.3 UMAP dimensionality reduction

The notebook configures UMAP with:

```text
n_neighbors = 15
n_components = 10
min_dist = 0.0
metric = cosine
random_state = 0
```

Embeddings are high-dimensional. UMAP produces a lower-dimensional
representation that makes density-based clustering easier. `random_state=0`
improves reproducibility, although results can still be affected by library and
hardware versions.

`n_neighbors` controls how local or global the retained structure is;
`n_components` is the size of the reduced space; and `min_dist=0.0` permits
tightly packed points, which can encourage compact clusters.

### 7.4 HDBSCAN clustering

The notebook uses:

```text
min_cluster_size = 3
prediction_data = True
```

HDBSCAN groups dense regions without requiring a predetermined number of
topics. Documents that do not belong confidently to a cluster receive topic
`-1`. A minimum cluster size of 3 is permissive and reasonable for a small
example, but it can create many small topics on a large dataset.

### 7.5 Topic representation

`CountVectorizer` removes English stop words and allows unigrams and bigrams.
BERTopic uses the resulting vocabulary for class-based TF-IDF (c-TF-IDF), which
highlights terms that are distinctive for a topic compared with the other
topics.

`KeyBERTInspired` then refines topic representations using semantic similarity.
This affects the words used to describe a topic; it does not replace the UMAP
and HDBSCAN clustering stages.

### 7.6 Training and inspection

The notebook builds a BERTopic model with the custom components, requests ten
words per topic, and calls:

```python
topics, probs = topic_model.fit_transform(documents, embeddings)
```

It then inspects the topic table, the outlier topic `-1`, and topic `2`. Topic
`2` is not guaranteed to exist in every run or dataset, so that cell can fail or
return no useful result if clustering changes.

Two interactive visualizations are created:

- `visualize_topics()` shows relationships among topics;
- `visualize_documents()` runs a separate two-dimensional UMAP projection and
  displays document positions.

The second UMAP call does not set `random_state`, so that visualization is not
fully reproducible across runs.

### 7.7 Saving the model

The final cell saves to:

```text
data/example_data/example_topic_model
```

It uses `safetensors`, includes c-TF-IDF state, and records the Sentence
Transformers model name. The destination is under the ignored `data/`
directory, so the trained model is not version-controlled.

## 8. Research design considerations

### Unit of analysis

The project currently supports paragraphs in the example notebook, speaker
turns, fallback sentences for unlabeled episodes, and 250-token chunks. These
units answer different questions. Before comparing topic models, state clearly
which unit is used and why it is appropriate for the research question.

### Reproducibility

For each result, record at least:

- Git commit;
- Python and dependency lock file;
- input-data version or checksum;
- embedding model name and, ideally, model revision;
- chunk size and preprocessing rules;
- BERTopic, UMAP, and HDBSCAN parameters;
- random seeds;
- number of documents, topics, and outliers.

The code pins the model name but not a Hugging Face model revision. A future
download under the same name could theoretically differ from an earlier cached
copy.

### Data provenance and ethics

Podcast transcripts may be copyrighted, incomplete, automatically generated,
or incorrect. Speaker labels can also be missing or wrong. Document where the
data came from, when it was collected, what access method was used, and which
quality checks were performed. Do not commit authentication cookies or other
credentials.

### Validation

Automated metrics should complement, not replace, human review. Inspect random
documents from each topic, ambiguous assignments, topic `-1`, and errors caused
by transcription or preprocessing. If models are compared, keep the corpus and
evaluation method fixed.

## 9. Current operational caveats

- There are no automated tests.
- There is no command-line interface or configuration file.
- Most scripts have side effects when imported.
- Paths assume execution from the repository root.
- Some steps download external resources during execution.
- Several stages skip existing outputs, which can leave stale results after
  code or input changes.
- Processed `.jsonl` files mix JSON and plain text.
- Processed speaker-turn files discard speaker identities.
- Embedding files rely on filename and row-order alignment rather than an
  explicit manifest.
- Errors during scraping are printed but not retried or summarized.
- The notebooks are duplicates and are not yet connected to the numbered
  preprocessing pipeline.

These caveats do not make the current code unusable. They identify assumptions
that should be controlled, reported, or improved before treating the pipeline
as a stable research instrument.

## 10. Sensible next improvements

A practical development order would be:

1. add small synthetic fixtures and unit tests for merging, sentence splitting,
   chunking, and metrics;
2. move each script's executable code into `main()` and add a main guard;
3. add command-line arguments or a configuration file for paths, model names,
   and chunk sizes;
4. validate input schemas and write a structured manifest of successes,
   failures, model versions, and output shapes;
5. save speaker labels alongside processed text;
6. use a conventional format such as JSONL objects or Parquet throughout;
7. connect notebooks to the processed data and precomputed embeddings;
8. separate the two notebooks into clearly named, genuinely different
   experiments;
9. add a reproducible evaluation notebook or script using `metrics.py`;
10. add CI smoke tests that do not require private data or Spotify access.

The best first tests are pure functions: `cues_into_turns()`,
`is_unlabelled()`, `turns_into_sentences()`, `count_tokens()`,
`chunk_episode()`, and `topic_diversity()`. They can be tested with small
in-memory examples and do not need the full private dataset.

