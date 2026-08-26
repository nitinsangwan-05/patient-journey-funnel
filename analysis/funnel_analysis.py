"""
funnel_analysis.py
----------------------------------
Diagnoses patient drop-off across the 5-stage T2D care funnel:

    Screening -> Diagnosis -> Treatment Initiation -> Follow-up -> Adherence

What this script does:
  1. Computes overall funnel counts and stage-to-stage drop-off rates,
     identifying the single largest leakage point.
  2. Segments drop-off by region and by insurance type to separate
     ACCESS-driven leakage (region) from COST-driven leakage (insurance).
  3. Saves summary tables to outputs/ and charts to visuals/.

Run from the project root:
    python3 analysis/funnel_analysis.py
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

pd.set_option("display.float_format", lambda x: f"{x:,.1f}")

# ----------------------------------------------------------------------
# Load data
# ----------------------------------------------------------------------
df = pd.read_csv("data/patient_journey_data.csv")

STAGES = [
    ("Screening", "reached_screening"),
    ("Diagnosis", "reached_diagnosis"),
    ("Treatment Initiation", "reached_treatment_initiation"),
    ("Follow-up", "reached_followup"),
    ("Adherence", "reached_adherence"),
]
stage_labels = [s[0] for s in STAGES]
stage_cols = [s[1] for s in STAGES]

# ----------------------------------------------------------------------
# 1. Overall funnel diagnostic
# ----------------------------------------------------------------------
counts = [df[c].sum() for c in stage_cols]
pct_of_start = [c / counts[0] * 100 for c in counts]

dropoff_n = [None] + [counts[i - 1] - counts[i] for i in range(1, len(counts))]
dropoff_pct = [None] + [
    (counts[i - 1] - counts[i]) / counts[i - 1] * 100 for i in range(1, len(counts))
]

funnel_summary = pd.DataFrame({
    "stage": stage_labels,
    "patients_remaining": counts,
    "pct_of_initial_cohort": [round(p, 1) for p in pct_of_start],
    "dropoff_from_prev_stage": dropoff_n,
    "dropoff_pct_from_prev_stage": [round(p, 1) if p is not None else None for p in dropoff_pct],
})
funnel_summary.to_csv("outputs/funnel_summary.csv", index=False)

worst_idx = int(np.nanargmax([np.nan if p is None else p for p in dropoff_pct]))
worst_stage = stage_labels[worst_idx]
worst_pct = dropoff_pct[worst_idx]

print("=" * 70)
print("OVERALL FUNNEL SUMMARY")
print("=" * 70)
print(funnel_summary.to_string(index=False))
print(f"\n>>> Largest single-stage leakage: {worst_pct:.1f}% drop-off entering "
      f"'{worst_stage}' stage (relative to the prior stage).")

# ----------------------------------------------------------------------
# 2. Segmented diagnostic — REGION (isolates access-driven leakage)
#    Screening -> Diagnosis is the stage most influenced by regional access
# ----------------------------------------------------------------------
region_summary = (
    df.groupby("region")
    .agg(
        cohort_size=("patient_id", "count"),
        diagnosed=("reached_diagnosis", "sum"),
    )
    .assign(diagnosis_rate_pct=lambda d: (d["diagnosed"] / d["cohort_size"] * 100).round(1))
    .sort_values("diagnosis_rate_pct")
)
region_summary.to_csv("outputs/region_segment_summary.csv")

print("\n" + "=" * 70)
print("SEGMENTED DIAGNOSTIC — REGION (Screening -> Diagnosis conversion)")
print("=" * 70)
print(region_summary.to_string())

# ----------------------------------------------------------------------
# 3. Segmented diagnostic — INSURANCE (isolates cost-driven leakage)
#    Diagnosis -> Treatment Initiation is the stage most influenced by cost
# ----------------------------------------------------------------------
diagnosed_df = df[df["reached_diagnosis"] == 1]
insurance_summary = (
    diagnosed_df.groupby("insurance_type")
    .agg(
        diagnosed_cohort=("patient_id", "count"),
        treated=("reached_treatment_initiation", "sum"),
    )
    .assign(treatment_initiation_rate_pct=lambda d: (d["treated"] / d["diagnosed_cohort"] * 100).round(1))
    .sort_values("treatment_initiation_rate_pct")
)
insurance_summary.to_csv("outputs/insurance_segment_summary.csv")

print("\n" + "=" * 70)
print("SEGMENTED DIAGNOSTIC — INSURANCE (Diagnosis -> Treatment Initiation conversion)")
print("=" * 70)
print(insurance_summary.to_string())

# Also check adherence rate by insurance among those who reached follow-up
followup_df = df[df["reached_followup"] == 1]
adherence_summary = (
    followup_df.groupby("insurance_type")
    .agg(
        followup_cohort=("patient_id", "count"),
        adherent=("reached_adherence", "sum"),
    )
    .assign(adherence_rate_pct=lambda d: (d["adherent"] / d["followup_cohort"] * 100).round(1))
    .sort_values("adherence_rate_pct")
)
adherence_summary.to_csv("outputs/insurance_adherence_summary.csv")

print("\n" + "=" * 70)
print("SEGMENTED DIAGNOSTIC — INSURANCE (Follow-up -> Long-Term Adherence conversion)")
print("=" * 70)
print(adherence_summary.to_string())

# ----------------------------------------------------------------------
# 4. Combined region x insurance leakage matrix (diagnosis conversion)
# ----------------------------------------------------------------------
combo = (
    df.pivot_table(
        index="region", columns="insurance_type",
        values="reached_diagnosis", aggfunc="mean"
    ) * 100
).round(1)
combo.to_csv("outputs/region_insurance_diagnosis_matrix.csv")

print("\n" + "=" * 70)
print("REGION x INSURANCE — Diagnosis conversion rate (%)")
print("=" * 70)
print(combo.to_string())

# ========================================================================
# VISUALIZATIONS
# ========================================================================
plt.rcParams.update({"figure.dpi": 110, "font.size": 10})

COLOR_MAIN = "#2C6E9E"
COLOR_HIGHLIGHT = "#D9534F"
COLOR_GRID = "#E5E5E5"

# ---- Chart 1: Funnel chart -------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 5))
bar_colors = [COLOR_HIGHLIGHT if lbl == worst_stage else COLOR_MAIN for lbl in stage_labels]
y_pos = np.arange(len(stage_labels))
ax.barh(y_pos, counts, color=bar_colors, edgecolor="white")
for i, (c, p) in enumerate(zip(counts, pct_of_start)):
    ax.text(c + 60, i, f"{c:,}  ({p:.1f}%)", va="center", fontsize=9)
ax.set_yticks(y_pos)
ax.set_yticklabels(stage_labels)
ax.invert_yaxis()
ax.set_xlabel("Patients remaining")
ax.set_title("T2D Care Journey Funnel (n=8,000 screened patients)", fontsize=12, fontweight="bold")
ax.set_xlim(0, counts[0] * 1.15)
ax.grid(axis="x", color=COLOR_GRID, linewidth=0.8)
ax.set_axisbelow(True)
for spine in ["top", "right", "left"]:
    ax.spines[spine].set_visible(False)
plt.tight_layout()
plt.savefig("visuals/funnel_chart.png", bbox_inches="tight")
plt.close()

# ---- Chart 2: Drop-off % by stage transition -------------------------------
transitions = [f"{stage_labels[i-1]}\n->\n{stage_labels[i]}" for i in range(1, len(stage_labels))]
dropoffs = dropoff_pct[1:]
fig, ax = plt.subplots(figsize=(8, 5))
colors = [COLOR_HIGHLIGHT if lbl == worst_stage else COLOR_MAIN for lbl in stage_labels[1:]]
bars = ax.bar(transitions, dropoffs, color=colors, edgecolor="white")
for b, v in zip(bars, dropoffs):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")
ax.set_ylabel("Drop-off (%) relative to prior stage")
ax.set_title("Stage-to-Stage Leakage — Diagnosis is the Primary Driver", fontsize=12, fontweight="bold")
ax.set_ylim(0, max(dropoffs) * 1.25)
ax.grid(axis="y", color=COLOR_GRID, linewidth=0.8)
ax.set_axisbelow(True)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
plt.tight_layout()
plt.savefig("visuals/dropoff_by_stage.png", bbox_inches="tight")
plt.close()

# ---- Chart 3: Diagnosis conversion rate by region ---------------------------
fig, ax = plt.subplots(figsize=(7, 4.5))
rs = region_summary.reset_index()
colors = [COLOR_HIGHLIGHT if r == "Rural" else COLOR_MAIN for r in rs["region"]]
bars = ax.bar(rs["region"], rs["diagnosis_rate_pct"], color=colors, edgecolor="white")
for b, v in zip(bars, rs["diagnosis_rate_pct"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")
ax.set_ylabel("Screening -> Diagnosis conversion (%)")
ax.set_title("Diagnosis Conversion by Region — Access Gap", fontsize=12, fontweight="bold")
ax.set_ylim(0, 100)
ax.grid(axis="y", color=COLOR_GRID, linewidth=0.8)
ax.set_axisbelow(True)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
plt.tight_layout()
plt.savefig("visuals/diagnosis_rate_by_region.png", bbox_inches="tight")
plt.close()

# ---- Chart 4: Treatment initiation & adherence rate by insurance -----------
fig, ax = plt.subplots(figsize=(8, 5))
ins = insurance_summary.reset_index().set_index("insurance_type")
adh = adherence_summary.reset_index().set_index("insurance_type")
order = ["Private", "Medicare", "Medicaid", "Uninsured"]
tx_vals = [ins.loc[i, "treatment_initiation_rate_pct"] for i in order]
adh_vals = [adh.loc[i, "adherence_rate_pct"] for i in order]

x = np.arange(len(order))
width = 0.35
b1 = ax.bar(x - width / 2, tx_vals, width, label="Diagnosis -> Treatment Initiation", color=COLOR_MAIN, edgecolor="white")
b2 = ax.bar(x + width / 2, adh_vals, width, label="Follow-up -> Adherence", color="#7FB3D5", edgecolor="white")
for b in list(b1) + list(b2):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{b.get_height():.0f}%", ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(order)
ax.set_ylabel("Conversion rate (%)")
ax.set_title("Cost-Sensitive Conversion Rates by Insurance Type", fontsize=12, fontweight="bold")
ax.set_ylim(0, 100)
ax.legend(loc="upper right", fontsize=8, frameon=False)
ax.grid(axis="y", color=COLOR_GRID, linewidth=0.8)
ax.set_axisbelow(True)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
plt.tight_layout()
plt.savefig("visuals/conversion_by_insurance.png", bbox_inches="tight")
plt.close()

# ---- Chart 5: Region x Insurance heatmap (diagnosis conversion) ------------
fig, ax = plt.subplots(figsize=(7, 5))
im = ax.imshow(combo.values, cmap="RdYlGn", vmin=20, vmax=80, aspect="auto")
ax.set_xticks(np.arange(len(combo.columns)))
ax.set_xticklabels(combo.columns)
ax.set_yticks(np.arange(len(combo.index)))
ax.set_yticklabels(combo.index)
for i in range(combo.shape[0]):
    for j in range(combo.shape[1]):
        ax.text(j, i, f"{combo.values[i, j]:.1f}%", ha="center", va="center", fontsize=9, color="black")
ax.set_title("Diagnosis Conversion Rate: Region x Insurance", fontsize=12, fontweight="bold")
fig.colorbar(im, ax=ax, label="Conversion rate (%)", shrink=0.8)
plt.tight_layout()
plt.savefig("visuals/region_insurance_heatmap.png", bbox_inches="tight")
plt.close()

print("\nSaved 5 charts to visuals/ and 5 summary tables to outputs/")
print("Done.")
