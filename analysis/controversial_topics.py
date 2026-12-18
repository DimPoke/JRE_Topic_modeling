import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import matplotlib.dates as mdates
from data_loader import load_quarterly_data

df = load_quarterly_data()

# Controversial share (% of classified topic mentions per quarter — normalizes for volume growth)
q_tot = df.groupby("quarter")["n_chunks"].sum()
q_con = df[df["is_controversial"]].groupby("quarter")["n_chunks"].sum()
q_pct = (q_con / q_tot * 100).fillna(0)

# Pre- vs. Post-2020 averages
pre, post = df[df["year"] <= 2019], df[df["year"] >= 2020]
pre_avg = pre[pre["is_controversial"]]["n_chunks"].sum() / pre["n_chunks"].sum() * 100
post_avg = post[post["is_controversial"]]["n_chunks"].sum() / post["n_chunks"].sum() * 100

fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=150)
ax.plot(q_pct.index, q_pct, color="#C0392B", lw=2.2, zorder=3)
ax.fill_between(q_pct.index, q_pct, color="#E74C3C", alpha=0.14, zorder=2)

# Pre- vs. Post-2020 reference averages
ax.hlines(pre_avg, pd.Timestamp("2010-01-01"), pd.Timestamp("2019-10-01"), colors="#555555", ls="--", lw=1.3, zorder=4)
ax.hlines(post_avg, pd.Timestamp("2020-01-01"), pd.Timestamp("2026-07-01"), colors="#8E1B1E", ls="--", lw=1.3, zorder=4)

pill = dict(boxstyle="round,pad=0.22", fc="white", ec="#E8B4B8", lw=0.6, alpha=0.94)
ax.text(
    pd.Timestamp("2010-04-01"), 11.5, f"2010–2019 Avg: {pre_avg:.1f}%",
    fontsize=8.6, fontweight="bold", color="#444444",
    bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#CCCCCC", lw=0.6, alpha=0.94), zorder=6,
)
ax.text(
    pd.Timestamp("2020-04-01"), 11.5, f"2020–2026 Avg: {post_avg:.1f}% (+{post_avg - pre_avg:.1f} pp)",
    fontsize=8.6, fontweight="bold", color="#8E1B1E", bbox=pill, zorder=6,
)

# Highlight key event peaks
events = [
    ("2020-07-01", "2020Q3\nCOVID / Police", (-135, 2)),
    ("2021-10-01", "2021Q4 Peak\nVaccines", (16, 4)),
    ("2024-04-01", "2024Q2\nGaza / Election", (14, 12)),
]
for dt, label, offset in events:
    ts = pd.Timestamp(dt)
    val = q_pct.loc[ts]
    ax.scatter(ts, val, color="#8E1B1E", s=50, zorder=5)
    ax.annotate(
        label, xy=(ts, val), xytext=offset, textcoords="offset points",
        fontsize=8.4, fontweight="bold", color="#7A1619", zorder=6,
        bbox=pill, arrowprops=dict(arrowstyle="->", color="#7A1619", lw=0.9),
    )

ax.set(ylim=(0, 58), ylabel="% of Classified Topic Mentions")
ax.set_title(
    "Controversial Topics Share Over Time (% of Classified Mentions, 2010–2026)",
    loc="left", fontsize=13, fontweight="bold", pad=12,
)
ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
ax.xaxis.set_major_locator(mdates.YearLocator(2))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.grid(axis="y", ls="--", alpha=0.35)
ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
plt.savefig("controversial_topics.png", dpi=150)
plt.show()