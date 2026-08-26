"""
generate_synthetic_data.py
----------------------------------
Generates a synthetic patient-level dataset simulating a 5-stage
Type 2 Diabetes (T2D) care journey funnel:

    1. Screening               -> every patient in the cohort has been screened
    2. Diagnosis                -> confirmed T2D diagnosis following screening
    3. Treatment Initiation     -> started on a T2D treatment regimen
    4. Follow-up Engagement     -> attended a structured follow-up visit
    5. Long-Term Adherence      -> sustained adherence to treatment (proxy: PDC >= 80% at 12 months)

Progression through each stage is NOT hardcoded to a fixed percentage.
Instead, each patient is assigned a region and insurance type, and stage
transition probabilities are modulated by those attributes -- mirroring
real-world access barriers (region -> screening/diagnostic access) and
cost barriers (insurance -> treatment initiation/adherence). The overall
funnel leakage numbers are an emergent result of these patient-level draws.

Output: data/patient_journey_data.csv (8,000 rows)
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ----------------------------------------------------------------------
# Reproducibility
# ----------------------------------------------------------------------
SEED = 42
rng = np.random.default_rng(SEED)

N_PATIENTS = 8000

# ----------------------------------------------------------------------
# 1. Patient attributes
# ----------------------------------------------------------------------
REGIONS = ["Urban", "Suburban", "Rural"]
REGION_WEIGHTS = [0.45, 0.35, 0.20]

INSURANCE_TYPES = ["Private", "Medicare", "Medicaid", "Uninsured"]
INSURANCE_WEIGHTS = [0.50, 0.25, 0.15, 0.10]

patient_id = np.arange(1, N_PATIENTS + 1)
region = rng.choice(REGIONS, size=N_PATIENTS, p=REGION_WEIGHTS)
insurance_type = rng.choice(INSURANCE_TYPES, size=N_PATIENTS, p=INSURANCE_WEIGHTS)

age = np.clip(rng.normal(58, 12, size=N_PATIENTS), 18, 90).round().astype(int)
sex = rng.choice(["Female", "Male"], size=N_PATIENTS, p=[0.51, 0.49])

# Baseline HbA1c at screening (mild clinical realism, not used in funnel logic)
baseline_hba1c = np.clip(rng.normal(6.6, 0.8, size=N_PATIENTS), 5.0, 12.0).round(1)

# Screening dates spread across the last 24 months
start_date = datetime(2024, 1, 1)
screening_offset_days = rng.integers(0, 730, size=N_PATIENTS)
screening_date = [start_date + timedelta(days=int(d)) for d in screening_offset_days]

# ----------------------------------------------------------------------
# 2. Stage transition probability model
# ----------------------------------------------------------------------
# Screening -> Diagnosis : primarily an ACCESS problem (region-driven)
#   Rural areas face fewer endocrinologists / lab access -> lower diagnosis follow-through
P_DIAGNOSIS_BY_REGION = {"Urban": 0.60, "Suburban": 0.55, "Rural": 0.35}

# Diagnosis -> Treatment Initiation : primarily a COST problem (insurance-driven)
#   Uninsured/Medicaid patients face higher out-of-pocket drug costs
P_TREATMENT_BY_INSURANCE = {"Private": 0.88, "Medicare": 0.85, "Medicaid": 0.75, "Uninsured": 0.45}

# Treatment Initiation -> Follow-up : mostly ACCESS (travel/appointment availability), mild effect
P_FOLLOWUP_BY_REGION = {"Urban": 0.90, "Suburban": 0.85, "Rural": 0.75}

# Follow-up -> Long-Term Adherence : mostly COST (ongoing prescription refills), mild effect
P_ADHERENCE_BY_INSURANCE = {"Private": 0.85, "Medicare": 0.82, "Medicaid": 0.70, "Uninsured": 0.50}

# ----------------------------------------------------------------------
# 3. Simulate sequential progression (each stage conditional on the last)
# ----------------------------------------------------------------------
reached_screening = np.ones(N_PATIENTS, dtype=int)  # cohort definition = all screened

p_diag = np.array([P_DIAGNOSIS_BY_REGION[r] for r in region])
reached_diagnosis = (rng.random(N_PATIENTS) < p_diag).astype(int)

p_tx = np.array([P_TREATMENT_BY_INSURANCE[i] for i in insurance_type])
reached_treatment = np.where(
    reached_diagnosis == 1,
    (rng.random(N_PATIENTS) < p_tx).astype(int),
    0,
)

p_fu = np.array([P_FOLLOWUP_BY_REGION[r] for r in region])
reached_followup = np.where(
    reached_treatment == 1,
    (rng.random(N_PATIENTS) < p_fu).astype(int),
    0,
)

p_adh = np.array([P_ADHERENCE_BY_INSURANCE[i] for i in insurance_type])
reached_adherence = np.where(
    reached_followup == 1,
    (rng.random(N_PATIENTS) < p_adh).astype(int),
    0,
)

# ----------------------------------------------------------------------
# 4. Derived event dates (only populated when the stage was reached)
# ----------------------------------------------------------------------
def stage_date(base_dates, reached_flags, min_lag, max_lag):
    out = []
    for base, flag in zip(base_dates, reached_flags):
        if flag:
            out.append(base + timedelta(days=int(rng.integers(min_lag, max_lag))))
        else:
            out.append(pd.NaT)
    return out

diagnosis_date = stage_date(screening_date, reached_diagnosis, 1, 45)
treatment_start_date = stage_date(diagnosis_date, reached_treatment, 1, 30)
followup_date = stage_date(treatment_start_date, reached_followup, 60, 120)
adherence_check_date = stage_date(followup_date, reached_adherence, 180, 240)

# ----------------------------------------------------------------------
# 5. Assemble final DataFrame
# ----------------------------------------------------------------------
df = pd.DataFrame({
    "patient_id": patient_id,
    "age": age,
    "sex": sex,
    "region": region,
    "insurance_type": insurance_type,
    "baseline_hba1c": baseline_hba1c,
    "screening_date": screening_date,
    "reached_screening": reached_screening,
    "reached_diagnosis": reached_diagnosis,
    "diagnosis_date": diagnosis_date,
    "reached_treatment_initiation": reached_treatment,
    "treatment_start_date": treatment_start_date,
    "reached_followup": reached_followup,
    "followup_date": followup_date,
    "reached_adherence": reached_adherence,
    "adherence_check_date": adherence_check_date,
})

output_path = "data/patient_journey_data.csv"
df.to_csv(output_path, index=False)

print(f"Generated {len(df):,} patient records -> {output_path}")
print("\nStage reach counts:")
for col in [
    "reached_screening", "reached_diagnosis",
    "reached_treatment_initiation", "reached_followup", "reached_adherence",
]:
    print(f"  {col:35s} {df[col].sum():>5,}  ({df[col].mean()*100:5.1f}% of cohort)")
