"""
intervention_impact.py
----------------------------------
Translates the funnel diagnostic into two quantified intervention scenarios:

  1. Rural Screening Partnerships
     -> Simulates closing part of the Rural diagnosis-conversion gap
        (34.9%) toward the Suburban benchmark (54.3%).

  2. Co-Pay Support for Uninsured / Medicaid Patients
     -> Simulates closing part of the Uninsured/Medicaid treatment-initiation
        gap toward the Private-insurance benchmark (87.7%).

This is a simple "what-if" reallocation model: it recomputes downstream
funnel counts assuming the targeted segment's conversion rate is lifted by
a stated percentage of the observed gap, holding all other rates fixed.
It is meant to size the opportunity directionally, not as a clinical or
financial forecast.

Run from the project root:
    python3 analysis/intervention_impact.py
"""

import pandas as pd
import numpy as np

df = pd.read_csv("data/patient_journey_data.csv")

GAP_CLOSURE = 0.50  # assume interventions close 50% of the observed gap

# ------------------------------------------------------------------
# Scenario 1: Rural Screening Partnerships
# Lift Rural screening->diagnosis conversion halfway to the Suburban rate
# ------------------------------------------------------------------
rural = df[df["region"] == "Rural"]
suburban_rate = df[df["region"] == "Suburban"]["reached_diagnosis"].mean()
rural_rate = rural["reached_diagnosis"].mean()
target_rural_rate = rural_rate + GAP_CLOSURE * (suburban_rate - rural_rate)

extra_rural_diagnoses = round(len(rural) * (target_rural_rate - rural_rate))

# Propagate downstream at the OVERALL average conversion rates for later stages
overall_tx_rate = df.loc[df["reached_diagnosis"] == 1, "reached_treatment_initiation"].mean()
overall_fu_rate = df.loc[df["reached_treatment_initiation"] == 1, "reached_followup"].mean()
overall_adh_rate = df.loc[df["reached_followup"] == 1, "reached_adherence"].mean()

downstream_adherent_gain_1 = (
    extra_rural_diagnoses * overall_tx_rate * overall_fu_rate * overall_adh_rate
)

# ------------------------------------------------------------------
# Scenario 2: Co-Pay Support for Uninsured / Medicaid
# Lift their diagnosis->treatment conversion halfway to the Private rate
# ------------------------------------------------------------------
diagnosed = df[df["reached_diagnosis"] == 1]
private_tx_rate = diagnosed.loc[diagnosed["insurance_type"] == "Private", "reached_treatment_initiation"].mean()

extra_treated_total = 0
for grp in ["Uninsured", "Medicaid"]:
    sub = diagnosed[diagnosed["insurance_type"] == grp]
    grp_rate = sub["reached_treatment_initiation"].mean()
    target_rate = grp_rate + GAP_CLOSURE * (private_tx_rate - grp_rate)
    extra_treated_total += round(len(sub) * (target_rate - grp_rate))

downstream_adherent_gain_2 = extra_treated_total * overall_fu_rate * overall_adh_rate

# ------------------------------------------------------------------
# Report
# ------------------------------------------------------------------
baseline_adherent = df["reached_adherence"].sum()

print("=" * 70)
print("INTERVENTION IMPACT MODELING (directional, 50% gap-closure assumption)")
print("=" * 70)
print(f"Baseline patients reaching long-term adherence: {baseline_adherent:,}\n")

print("Scenario 1 — Rural Screening Partnerships")
print(f"  Rural diagnosis conversion: {rural_rate*100:.1f}% -> target {target_rural_rate*100:.1f}% "
      f"(halfway to Suburban's {suburban_rate*100:.1f}%)")
print(f"  Additional patients diagnosed: +{extra_rural_diagnoses:,}")
print(f"  Estimated additional patients reaching adherence: +{downstream_adherent_gain_1:,.0f}\n")

print("Scenario 2 — Co-Pay Support for Uninsured / Medicaid")
print(f"  Target: lift treatment-initiation conversion halfway to Private's {private_tx_rate*100:.1f}%")
print(f"  Additional patients initiating treatment: +{extra_treated_total:,}")
print(f"  Estimated additional patients reaching adherence: +{downstream_adherent_gain_2:,.0f}\n")

combined_gain = downstream_adherent_gain_1 + downstream_adherent_gain_2
combined_pct = combined_gain / baseline_adherent * 100
print(f"Combined estimated lift in long-term adherence: +{combined_gain:,.0f} patients "
      f"({combined_pct:.1f}% relative increase over baseline)")

# Save as a small summary table
summary = pd.DataFrame([
    {
        "intervention": "Rural Screening Partnerships",
        "target_stage": "Screening -> Diagnosis",
        "segment": "Rural",
        "baseline_conversion_pct": round(rural_rate * 100, 1),
        "target_conversion_pct": round(target_rural_rate * 100, 1),
        "est_additional_adherent_patients": round(downstream_adherent_gain_1),
    },
    {
        "intervention": "Co-Pay Support (Uninsured/Medicaid)",
        "target_stage": "Diagnosis -> Treatment Initiation",
        "segment": "Uninsured + Medicaid",
        "baseline_conversion_pct": None,
        "target_conversion_pct": None,
        "est_additional_adherent_patients": round(downstream_adherent_gain_2),
    },
])
summary.to_csv("outputs/intervention_impact_summary.csv", index=False)
print("\nSaved outputs/intervention_impact_summary.csv")
