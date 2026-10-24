"""
Metrics for comparison of topic models.

AI usage: Claude (Anthropic) was used in October 2026 to:
- Generate the initial code for this script

The code was reviewed and revised by CW.

Topic diversity  and topic coherence are two standard metrics 
in the litterature for evaluating topic quality, 
known to correlate with human preferences.

There is a trade-off between diversity and coherence, 
and for good topics, both are usually high.
"""

from gensim.corpora import Dictionary
from gensim.models import CoherenceModel


def topic_diversity(topic_model, top_n=10):

    words = []
    for topic_id, topic_words in topic_model.get_topics().items():
        if topic_id == -1:
            continue
        words.extend(word for word, _ in topic_words[:top_n])
    return len(set(words)) / len(words)


def topic_coherence(topic_model, documents):
    
    # Preprocess docs the same way BERTopic's vectorizer did (tokenized)
    analyzer = topic_model.vectorizer_model.build_analyzer()
    tokens = [analyzer(doc) for doc in documents]

    dictionary = Dictionary(tokens)
    corpus = [dictionary.doc2bow(token) for token in tokens]

    topic_words = [
                    [word for word, _ in words[:10]]
                          for topic_id, words in topic_model.get_topics().items()
                          if topic_id != -1  # exclude outliers
                  ]

    coherence_model = CoherenceModel(
        topics=topic_words,
        texts=tokens,
        corpus=corpus,
        dictionary=dictionary,
        coherence="u_mass"  # "c_v" is slowest but matches human judgement best. "u_mass" is fastest and needs no external reference, useful for quick iteration.
    )

    return coherence_model.get_coherence()