import ast
from pathlib import Path
import pandas as pd
import numpy as np

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "topics"

COUNTS_PATH = DATA_DIR / "release_dates_per_topic" / "topic_date_counts.csv"
TOPICS_PATH = DATA_DIR / "topics.csv"
HIERARCHY_PATH = DATA_DIR / "hierarchy" / "hierarchical_topics.csv"
CONTROVERSIAL_PATH = BASE_DIR.parent / "Project" / "controversial_topics.xlsx"

START_DATE = "2010-01-01"
WINDOW = 8                   # 2-year rolling baseline (quarters)
MIN_PERIODS = 4              # 1-year minimum history
Z_THRESHOLD = 3.0            # Rolling Z-score threshold
MIN_ACTIVE_DAYS = 3          # Spread across at least 3 distinct release days
MAX_SINGLE_DAY_SHARE = 0.50  # No single day/episode > 50% of quarter's chunks
HIERARCHY_CUTOFF = 1.07      # Dendrogram distance cutoff (largest natural gap -> 8 clusters, no 'Other')


def cut_hierarchy(hierarchy_path, topics_df, threshold=HIERARCHY_CUTOFF):
    """Cut BERTopic hierarchical_topics.csv at distance `threshold` and auto-label clusters."""
    ht = pd.read_csv(hierarchy_path)
    node_topics = {int(r["Parent_ID"]): ast.literal_eval(r["Topics"]) for _, r in ht.iterrows()}
    node_dist = {int(r["Parent_ID"]): float(r["Distance"]) for _, r in ht.iterrows()}
    children = {int(r["Parent_ID"]): (int(r["Child_Left_ID"]), int(r["Child_Right_ID"])) for _, r in ht.iterrows()}

    clusters, stack = [], [int(ht["Parent_ID"].max())]
    while stack:
        node = stack.pop()
        if node in node_dist and node_dist[node] > threshold:
            left, right = children[node]
            stack.extend([right, left])
        else:
            clusters.append(node_topics.get(node, [node]))

    # Order clusters by total chunk count (C0 = largest) and auto-label by top 3 topics
    topic_sizes = topics_df.set_index("topic")["total_topic_chunks"]
    topic_labels = topics_df.set_index("topic")["label"]
    clusters.sort(key=lambda tlist: topic_sizes.reindex(tlist).sum(), reverse=True)

    rows = []
    for cid, tlist in enumerate(clusters):
        top3 = topic_sizes.reindex(tlist).nlargest(3).index.map(topic_labels).tolist()
        group_name = f"C{cid}: {', '.join(top3)}"
        for t in tlist:
            rows.append({"topic": t, "cluster": cid, "cluster_group": group_name})
    return pd.DataFrame(rows)


def load_quarterly_data():
    """Load all source files and return a clean quarterly topic DataFrame."""
    counts = pd.read_csv(COUNTS_PATH, parse_dates=["release_date"])
    counts = counts[counts["release_date"] >= START_DATE].copy()
    counts["quarter"] = counts["release_date"].dt.to_period("Q").dt.to_timestamp()

    topics = pd.read_csv(TOPICS_PATH)[["Topic_ID", "Label", "n"]].rename(
        columns={"Topic_ID": "topic", "Label": "label", "n": "total_topic_chunks"}
    )
    topics["label"] = topics["label"].astype(str).str.strip()

    cluster_df = cut_hierarchy(HIERARCHY_PATH, topics, threshold=HIERARCHY_CUTOFF)

    contro = pd.read_excel(CONTROVERSIAL_PATH)[["topic_id", "binary"]].rename(
        columns={"topic_id": "topic", "binary": "is_controversial"}
    )
    contro["is_controversial"] = contro["is_controversial"].astype(bool)

    # Total podcast airtime per quarter (KEEP topic -1 in denominator)
    quarterly_totals = (
        counts.groupby("quarter", as_index=False)["n_chunks"]
        .sum()
        .rename(columns={"n_chunks": "total_chunks"})
    )

    # Aggregate per topic per quarter (EXCLUDE topic -1 from analysis rows)
    valid = counts[counts["topic"] != -1].copy()
    valid["has_mention"] = valid["n_chunks"] > 0

    q = (
        valid.groupby(["topic", "quarter"], as_index=False)
        .agg(
            n_chunks=("n_chunks", "sum"),
            active_days=("has_mention", "sum"),
            max_day_chunks=("n_chunks", "max"),
        )
        .merge(quarterly_totals, on="quarter", how="left")
        .merge(topics, on="topic", how="left")
        .merge(cluster_df, on="topic", how="left")
        .merge(contro, on="topic", how="left")
    )

    q["year"] = q["quarter"].dt.year
    q["quarter_label"] = q["quarter"].dt.to_period("Q").astype(str)
    q["share"] = q["n_chunks"] / q["total_chunks"]
    q["max_day_share"] = np.where(q["n_chunks"] > 0, q["max_day_chunks"] / q["n_chunks"], np.nan)

    # Shifted 8-quarter rolling Z-score
    q = q.sort_values(["topic", "quarter"])
    g = q.groupby("topic")["share"]
    q["rolling_mean"] = g.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=MIN_PERIODS).mean())
    q["rolling_std"] = g.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=MIN_PERIODS).std())
    q["upper_threshold"] = q["rolling_mean"] + Z_THRESHOLD * q["rolling_std"]
    q["z_score"] = np.where(q["rolling_std"] > 0, (q["share"] - q["rolling_mean"]) / q["rolling_std"], np.nan)

    q["is_trending"] = (
        (q["z_score"] >= Z_THRESHOLD)
        & (q["active_days"] >= MIN_ACTIVE_DAYS)
        & (q["max_day_share"] <= MAX_SINGLE_DAY_SHARE)
    )

    return q


# Code was partially generated by Gemini 4 Neon