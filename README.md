# NUS Churning Project: Telco Customer Churn

**Audience:** marketing team.
**Purpose:** who is leaving, why (as far as the data can tell), which customers to target, and when a retention campaign pays.

Data: 7,043 telecom customers (`Project/churn.csv`), of whom **1,869 (26.5%) churned**.
Built with **Orange** (visual workflow) and **Python/Colab**, using only methods from the NUS course slides.

> **Status:** complete. Orange workflow O1–O6, a fairness flag, and Colab C1–C4 (data preparation and tuning check, profit by cutoff, fairness, trial design).

---

## 1. Key takeaways for marketing

1. **Contract is the biggest driver.** Month-to-month customers churn at **42.7%**, one-year at 11.3% and two-year at **2.8%**.
2. **The first year is the danger zone.** Customers in their first 12 months churn at **47.4%**; those with 4+ years churn at 9.5%.
3. **Fiber customers churn most** (41.9%, vs 19.0% for DSL and 7.4% for phone-only), even though fiber is the premium product.
4. **A high bill hurts most when the customer is new.** New customers (0–12 months) paying $90+ churn at **76%**.
5. **Add-ons and autopay go with staying.** Among long-tenure customers, 47% have OnlineSecurity (vs 10% of new customers) and 67% use autopay (vs 17%).
6. **Churners are worth more than average.** They are 26.5% of customers but **30.5% of monthly revenue (~$139k/month)**.

## 2. The three churner segments (k-Means, k = 3)

| Segment | Size | Tenure | Bill | Profile | Share of lost revenue | Suggested offer |
|---|---|---|---|---|---|---|
| **C1 New fiber, no contract** | 950 (51%) | median 7 months | $83.8 | 96% fiber, 98% month-to-month, 68% e-check, ~11% have security/support | **57%** | First-90-days onboarding, 1-year-contract discount, free OnlineSecurity/TechSupport trial, autopay |
| **C2 Loyal premium** | 454 (24%) | avg 48 months | $91.9 | 86% fiber, 72% stream TV, 60% have a partner | 30% | Loyalty rewards, price review at renewal, proactive check-in |
| **C3 New budget** | 465 (25%) | median 3 months | $38.3 | DSL 76% / phone-only 24%, 94% month-to-month | 13% | Low-cost automated welcome, cheap starter bundle |

**Priority:** C1 is half the churners and more than half the lost revenue.

## 3. The prediction model

- 5 models compared (Logistic Regression, Tree, kNN, SVM, Neural Network), tuned on a validation set and scored once on an untouched test set.
- **Chosen: Logistic Regression, test AUC 0.847.** It is simple, explainable, and tied with the Neural Network.
- At the default 0.5 cutoff it catches **188 of 374** churners in the test set, with 84 false alarms.

## 4. When does a retention campaign pay? (Colab C2)

Base assumptions (change them in the notebook): margin 30% of the bill, 12-month horizon, **$50 offer, 30% success rate**.

| Policy | Targeted | Profit (test set = 20% of customers) |
|---|---|---|
| Target everyone | 1,408 | **−$40,756** |
| Default cutoff 0.50 | 272 | $2,991 |
| **Best cutoff 0.57** | 205 | **$3,397** (≈ $17k across all customers) |

- **The offer must work at least 22.5% of the time** (break-even success rate) to pay for itself.
- **The margins are thin.** If the offer works only 10% of the time, or costs $100, no targeting makes money at a 30% margin.

## 5. ⚠ Fairness: who gets wrongly flagged? (Colab C3)

At the 0.57 cutoff, share of customers who were **staying** but got flagged as leavers:

| Group | Wrongly flagged | vs other group | Verdict |
|---|---|---|---|
| Seniors | **18.1%** | 3.4% | **5.3×, FLAG** |
| No dependents | 7.9% | 0.5% | **15.8×, FLAG** (also a proxy for age) |
| No partner | 8.4% | 2.4% | **3.5×, FLAG** |
| Female vs male | 5.7% | 4.7% | 1.2×, ok |

- **Per flag, the model is equally right for every group** (≈ 73–74% of flagged customers really churn). It is just *more suspicious* of these groups, because they really do churn more.
- **For campaigns:** don't use pressure tactics on flagged customers. Use soft, opt-in offers, have a person review senior flags, and track these rates every campaign.
- A separate, stricter cutoff for seniors would equalise false alarms, but it would catch only 20% of senior churners (vs 62%) and cut profit 22%. It is also age-based treatment, so it needs legal review first.

## 6. Test the offer before scaling it (Colab C4)

A prediction says *who* is at risk. It doesn't prove the offer makes them stay. Run a **randomised trial**: top-risk customers split into offer vs no offer.

- **A trial of ~100 per group reliably detects only an offer that saves ≥ 25% of churners.** It misses a real 10% effect 78% of the time.
- **Plan ~600 customers per group** to measure a 10% effect (≈ the whole customer base's top-risk group).
- **"No detectable effect" from a small trial ≠ "the offer doesn't work."**

## 7. Findings vs hypotheses

Everything in sections 1–6 is **measured from the data** (C4's trial is a simulation of the design). These are **hypotheses to test with a trial**, not facts:

- Long-tenure month-to-month customers *may* be ex-contract customers who were never offered a renewal. The data has no contract history.
- Bill shock after introductory pricing, fiber service quality, and streaming moving to competitors are all plausible but unproven.

The data is one snapshot. It shows patterns, not causes.

---

## What's where

| Path | What it is |
|---|---|
| `Final Churn Project/insights_notes.md` | **Start here.** Plain-language findings, segments, profit and fairness notes |
| `Final Churn Project/churn_log.xlsx` | Full audit log. **Steps** (every action, why, settings, outcome, slide reference, screenshot), **Data changes**, **Tuning runs** (46 runs), **Final results** (test metrics per model) |
| `Final Churn Project/churn_final.ows` | Orange workflow (open in Orange 3), with colour-coded WHY / HOW / OUTCOME notes per group |
| `Final Churn Project/churn_colab.ipynb` | Colab notebook (C1–C4), saved with outputs, ending in a one-table summary |
| `Final Churn Project/Churn_Project_Guide.pdf` | **Plain-language guide** to every method and result, with tough FAQs per section (start here for the presentation) |
| `Final Churn Project/tech_summary.md` | One-page summary of the technical side: pipeline, models, tuning, cutoff, fairness, trial |
| `Final Churn Project/o5_test_predictions.csv` | Churn probability for each of the 1,408 test customers from the chosen model, exported from Orange |
| `Final Churn Project/screenshots/` | All charts and canvas screenshots. `FULL_workflow.png` is the whole workflow; `archive_removed_widgets/` holds charts from widgets later removed |
| `Final Churn Project/nb_src/` | Source used to build and run the notebook (`cells.py`, `build_notebook.py`) |
| `Project/churn.csv` | Raw data (7,043 customers) |
| `Project/Project Brief.pdf` | The project brief |

## How to open

- **Orange:** install Orange 3 and open `churn_final.ows`. The File widget points to `Project/churn.csv`; if prompted, re-select it.
- **Colab:** open `churn_colab.ipynb` in Google Colab, upload `Project/churn.csv` and `Final Churn Project/o5_test_predictions.csv`, then *Run all*.
