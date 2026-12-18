import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from data_loader import load_quarterly_data, Z_THRESHOLD

df = load_quarterly_data()
df[["share", "rolling_mean", "upper_threshold"]] *= 100
top_15 = df[df["is_trending"]].groupby("label")["z_score"].max().nlargest(15).index

fig, axes = plt.subplots(5, 3, figsize=(15, 16.5), dpi=150, sharex=True)

for idx, (ax, lbl) in enumerate(zip(axes.flat, top_15), start=1):
    sub = df[df["label"] == lbl]
    tr = sub[sub["is_trending"]]

    ax.plot(sub["quarter"], sub["share"], color="#1f4e78", lw=1.7, label="Quarterly Share (%)", zorder=3)
    ax.plot(sub["quarter"], sub["rolling_mean"], color="#7f8c8d", ls="--", lw=1.1, label="8Q Rolling Mean")
    ax.fill_between(sub["quarter"], sub["rolling_mean"], sub["upper_threshold"],
                    color="#95a5a6", alpha=0.22, label=f"{Z_THRESHOLD:g}σ Threshold Band")
    ax.scatter(tr["quarter"], tr["share"], color="#d62728", s=36, zorder=4,
               label=f"Trending Quarter (Z ≥ {Z_THRESHOLD:g})")

    peak = tr.loc[tr["z_score"].idxmax()]
    offset, ha, va = (-10, 0), "right", "center"
    if peak["quarter"].year < 2013:
        offset, ha, va = (8, 10), "left", "bottom"
    elif peak["quarter"].year < 2014:
        offset, ha, va = (-6, 14), "right", "bottom"
    ax.annotate(
        f"{peak['quarter_label']}\n(Z={peak['z_score']:.1f})",
        xy=(peak["quarter"], peak["share"]), xytext=offset, textcoords="offset points",
        ha=ha, va=va, fontsize=8.5, fontweight="bold", color="#a91e1e",
        arrowprops=dict(arrowstyle="->", color="#a91e1e", lw=0.85),
    )

    ax.set_title(f"{idx}. {lbl}", loc="left", fontsize=11.5, fontweight="bold")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=1))
    ax.grid(axis="y", ls="--", alpha=0.35)
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(y=0.12)
    ax.set_ylim(bottom=0)

fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.972), ncol=4, frameon=False)
fig.suptitle("Top 15 Spiking Topics: Quarterly Share", fontsize=14, fontweight="bold", y=0.992)
plt.tight_layout(rect=[0, 0, 1, 0.955])
plt.savefig("top_15_trends.png", dpi=150)
plt.show()
