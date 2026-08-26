# Patient Journey Funnel Diagnostic — Type 2 Diabetes Care

A funnel diagnostic analysis of a synthetic 8,000-patient Type 2 Diabetes (T2D) care journey, from initial screening through long-term treatment adherence. The project identifies where patients leak out of the care pathway, separates **access-driven** leakage (region) from **cost-driven** leakage (insurance type), and quantifies the impact of two targeted interventions.

> **Note on data:** This project uses a fully synthetic dataset generated with NumPy (see [Methodology](#methodology)). No real patient data is used or required. Stage-transition probabilities are seeded with realistic access/cost assumptions, and the leakage patterns described below are an *emergent result* of those patient-level simulations, not hardcoded outputs.

---

## Key Findings

- **46.5% of patients drop off between Screening and Diagnosis** — by far the largest single-stage leakage point in the funnel, more than double the next-largest drop.
- Of the 8,000 screened patients, only **2,407 (30.1%)** reach long-term treatment adherence.
- **Region drives the diagnosis gap:** Rural patients convert from screening to diagnosis at **34.9%**, vs. **60.9%** for Urban patients — a 26-point access gap.
- **Insurance drives the treatment gap:** Uninsured patients convert from diagnosis to treatment initiation at just **43.9%**, vs. **87.7%** for privately insured patients.
- The compounded effect is starkest for **Rural + Uninsured** patients, who see only a **28.3%** diagnosis conversion rate — the worst cell in the region × insurance matrix.

| Stage | Patients Remaining | % of Cohort | Drop-off vs. Prior Stage |
|---|---:|---:|---:|
| Screening | 8,000 | 100.0% | — |
| **Diagnosis** | **4,282** | **53.5%** | **46.5%** ⬅ largest leakage |
| Treatment Initiation | 3,461 | 43.3% | 19.2% |
| Follow-up | 2,981 | 37.3% | 13.9% |
| Adherence | 2,407 | 30.1% | 19.3% |

![Funnel Chart](visuals/funnel_chart.png)
![Drop-off by Stage](visuals/dropoff_by_stage.png)

---

## Segmentation: Isolating Access vs. Cost Drivers

**Region → Screening-to-Diagnosis conversion**

![Diagnosis Rate by Region](visuals/diagnosis_rate_by_region.png)

**Insurance → Treatment Initiation & Adherence conversion**

![Conversion by Insurance](visuals/conversion_by_insurance.png)

**Combined view — Region × Insurance diagnosis conversion**

![Region Insurance Heatmap](visuals/region_insurance_heatmap.png)

---

## Recommendations

### 1. Rural Screening Partnerships
Rural patients are diagnosed at roughly half the rate of Urban patients after screening, pointing to a lab/specialist-access bottleneck rather than a screening-uptake problem. Partnering with rural clinics, mobile diagnostic units, or telehealth endocrinology consults to close this gap is the highest-leverage single intervention in the funnel, since diagnosis is the largest leakage stage overall.

### 2. Co-Pay Support for Uninsured / Medicaid Patients
Once diagnosed, Uninsured and Medicaid patients initiate treatment at 44–74% of the rate of privately insured patients — a cost barrier, not a clinical one. A co-pay assistance or patient support program targeted at these segments addresses the second-largest structural gap in the funnel.

### Modeled Impact
Assuming each intervention closes **50% of the observed conversion gap** for its target segment (see `analysis/intervention_impact.py`):

| Intervention | Target Stage | Est. Additional Patients Reaching Adherence |
|---|---|---:|
| Rural Screening Partnerships | Screening → Diagnosis | +85 |
| Co-Pay Support (Uninsured/Medicaid) | Diagnosis → Treatment Initiation | +93 |
| **Combined** | | **+179 (+7.4% over baseline)** |

This is a directional sizing model, not a clinical or financial forecast — it's meant to translate funnel diagnostics into an estimated business/patient-outcome case for prioritizing interventions.

---

## Methodology

1. **Synthetic data generation** (`data/generate_synthetic_data.py`): 8,000 patients are assigned a region (Urban/Suburban/Rural) and insurance type (Private/Medicare/Medicaid/Uninsured) from realistic population weights. Each patient then progresses sequentially through 5 funnel stages, where progression at each stage is a random draw against a stage-specific probability that depends on the patient's region (for access-sensitive stages) or insurance type (for cost-sensitive stages). This means the aggregate leakage numbers reported above emerge from 8,000 independent patient-level simulations — they aren't set directly.
2. **Funnel diagnostic** (`analysis/funnel_analysis.py`): computes stage-by-stage counts and drop-off rates, identifies the largest leakage point, and segments conversion rates by region and insurance type to separate access- from cost-driven leakage.
3. **Intervention impact modeling** (`analysis/intervention_impact.py`): a simple gap-closure simulation that estimates the downstream adherence impact of closing part of the region/insurance conversion gaps.

## Project Structure

```
patient-journey-funnel-diagnostic/
├── data/
│   ├── generate_synthetic_data.py   # synthetic dataset generator
│   └── patient_journey_data.csv     # generated 8,000-patient dataset
├── analysis/
│   ├── funnel_analysis.py           # core funnel diagnostic + charts
│   └── intervention_impact.py       # quantifies recommendation impact
├── visuals/                         # generated PNG charts
├── outputs/                         # generated summary CSVs
├── requirements.txt
└── README.md
```

## How to Run

```bash
git clone <this-repo-url>
cd patient-journey-funnel-diagnostic
pip install -r requirements.txt

# 1. Generate the synthetic dataset
python3 data/generate_synthetic_data.py

# 2. Run the funnel diagnostic (produces outputs/ and visuals/)
python3 analysis/funnel_analysis.py

# 3. Run the intervention impact model
python3 analysis/intervention_impact.py
```

## Tech Stack

Python · Pandas · NumPy · Matplotlib · Git/GitHub

## License

MIT
