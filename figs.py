#!/usr/bin/env python3
"""Generate the deep-dive diagrams as vector PDFs (matplotlib)."""
import os, matplotlib
matplotlib.use("Agg")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
os.makedirs("docs/fig", exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "sans-serif", "svg.fonttype": "none"})
BLUE, LB, GRAY, GREEN, RED = "#34507a", "#e9eff7", "#7a7a7a", "#2e7d4f", "#b3402f"

def box(ax, x, y, w, h, title, sub="", fc=LB, ec=BLUE):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.05", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h * (0.66 if sub else 0.5), title, ha="center", va="center", weight="bold", fontsize=8.5)
    if sub: ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=6.6, color="#444")

def arr(ax, x1, y1, x2, y2, color=GRAY, rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, lw=1.3,
                 color=color, connectionstyle=f"arc3,rad={rad}"))

# --- 1. architecture pipeline ---
fig, ax = plt.subplots(figsize=(11, 3.1)); ax.set_xlim(0, 11); ax.set_ylim(0, 3); ax.axis("off")
stages = [("Sources", "register / GLEIF\nOSM / news / markets"),
          ("Graph substrate", "5.3M firms, 2M officers\n949k addr + provenance"),
          ("Latent fabric", "name + behaviour\nembeddings"),
          ("Emergent\ncommunities", "Louvain on k-NN"),
          ("Causal genes", "LLM-generated\n+ calibrated"),
          ("Decoders", "lead-gen / cascade")]
w = 1.5; gap = (11 - 6 * w) / 7
xs = [gap + i * (w + gap) for i in range(6)]
for i, (t, s) in enumerate(stages):
    box(ax, xs[i], 1.35, w, 1.2, t, s)
    if i: arr(ax, xs[i - 1] + w, 1.95, xs[i], 1.95)
arr(ax, xs[5] + w / 2, 1.35, xs[4] + w / 2, 1.35, color="#aa8", rad=-0.45)
ax.text(5.5, 0.55, r"outcomes $\rightarrow$ learn $\theta=\{w_{ij},\gamma,\alpha,\mathrm{kernels}\}$ via JAX   [gated on client data]",
        ha="center", fontsize=7.6, style="italic", color="#777")
fig.savefig("docs/fig/architecture.pdf", bbox_inches="tight"); plt.close(fig)

# --- 2. three-proximity lead-gen ---
fig, ax = plt.subplots(figsize=(8.4, 3.1)); ax.set_xlim(0, 8.4); ax.set_ylim(0, 3); ax.axis("off")
box(ax, 0.2, 1.15, 1.5, 0.8, "seed firms", "good clients", fc="#eef3ea", ec=GREEN)
legs = [("(a) close-to", "RWR / PPR\nshared addr + ownership", 2.35),
        ("(b) acts-like", "behavioural\nfingerprint cosine", 1.1),
        ("(c) looks-like", "name/sector\nembedding cosine", -0.15)]
for t, s, y in legs:
    box(ax, 3.0, y + 0.05, 1.95, 0.95, t, s); arr(ax, 1.7, 1.55, 3.0, y + 0.5)
box(ax, 5.6, 1.05, 1.45, 1.0, "fused score", "coverage-\nadaptive w", fc="#f3eef7", ec="#6a4a86")
for _, _, y in legs: arr(ax, 4.95, y + 0.5, 5.6, 1.55)
box(ax, 7.15, 1.15, 1.05, 0.8, "ranked\nleads", "+ why + src", fc=LB)
arr(ax, 7.05, 1.55, 7.15, 1.55)
fig.savefig("docs/fig/leadgen.pdf", bbox_inches="tight"); plt.close(fig)

# --- 3. cascade propagation chain ---
fig, ax = plt.subplots(figsize=(11, 2.5)); ax.set_xlim(0, 11); ax.set_ylim(0, 2.5); ax.axis("off")
box(ax, 0.15, 0.85, 1.65, 0.95, "shock", "Taiwan event\n$P=0.51$", fc="#f7efe9", ec="#a8702f")
chain = [("Semicond.", "$-0.9$", RED), ("Electronics", "$-0.8$", RED),
         ("Shipping", "$-0.7$", RED), ("Crude oil", "$+0.8$", GREEN), ("Equities", "$-0.7$", RED)]
x = 2.1; bw = 1.45
for i, (t, m, c) in enumerate(chain):
    box(ax, x, 0.85, bw, 0.95, t, m, fc="#f4f6f9", ec=c)
    arr(ax, x - 0.3, 1.32, x, 1.32)
    x += bw + 0.3
ax.text(5.5, 0.35, r"expected impact $\;\mathbb{E}[\mathrm{impact}_i]=\sum_e P(e)\,\mathrm{effect}(e\!\to\! i)$  $\rightarrow$ exposed firms (latent landing)",
        ha="center", fontsize=7.8, color="#555")
fig.savefig("docs/fig/cascade.pdf", bbox_inches="tight"); plt.close(fig)

# --- 4. benchmark bars ---
fig, ax = plt.subplots(figsize=(5.4, 3.2))
labels = ["recall@50", "recall@100"]; base = [0.62, 0.72]; tp = [0.83, 0.84]
x = np.arange(2); bw = 0.36
ax.bar(x - bw / 2, base, bw, label="latent baseline", color="#b9c4d0")
ax.bar(x + bw / 2, tp, bw, label="three-proximity", color=BLUE)
for xi, b, t in zip(x, base, tp):
    ax.text(xi - bw / 2, b + 0.02, f"{b:.2f}", ha="center", fontsize=7.5)
    ax.text(xi + bw / 2, t + 0.02, f"{t:.2f}", ha="center", fontsize=7.5)
ax.set_xticks(x); ax.set_xticklabels(labels); ax.set_ylim(0, 1.0); ax.set_ylabel("mean recall")
ax.set_title("Lead-gen vs baseline\n29 corporate-group cohorts (held-out)", fontsize=9)
ax.legend(frameon=False, fontsize=8, loc="upper left")
for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
fig.savefig("docs/fig/benchmark.pdf", bbox_inches="tight"); plt.close(fig)
print("wrote 4 figures to docs/fig/")
