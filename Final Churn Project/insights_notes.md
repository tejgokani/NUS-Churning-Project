# Churn Project: Insight Notes

Findings worth using in the presentation and Colab write-up.
Source: `Project/churn.csv` (7,043 customers), all rows.

---

## Why do long-tenure customers churn less?

From O2 EDA (Distributions: tenure, split by Churn).

| Tenure (months) | Customers | Churn | Month-to-month churn | Have OnlineSecurity | Pay automatically |
|---|---|---|---|---|---|
| 0–6   | 1,481 | **52.9%** | 55.2% | 10% | 17% |
| 7–12  |   705 | 35.9% | 42.0% | 18% | 30% |
| 13–24 | 1,024 | 28.7% | 37.7% | 23% | 35% |
| 25–48 | 1,594 | 20.4% | 32.9% | 29% | 47% |
| 49–72 | 2,239 | **9.5%** | 26.0% | 47% | 67% |

### Reason 1: Survivorship. Tenure partly measures "already stayed"

- Among **month-to-month customers only**, churn still falls from **55%** (0–6 months) to **26%** (49–72 months). Contract type doesn't explain all of the tenure effect.
- Customers who were a poor fit (service problems, a bill higher than expected, a better offer elsewhere) find out early and leave early.
- So the customers still here after 4+ years are mostly the satisfied ones. **A long tenure doesn't make people loyal; loyal people end up with long tenure.**

### Reason 2: Switching costs build up over time

- Long-tenure customers have more add-ons: **47%** have OnlineSecurity vs **10%** of new customers.
- More of them pay automatically: **67%** vs **17%**.
- Each extra service, and a bill that pays itself, makes leaving more hassle. With autopay the customer doesn't see the bill every month, so price shocks are less noticeable.
- Long-tenure customers actually pay **more** per month ($73.9 vs $54.7) and still churn less, so price isn't the main driver.

### Caveat

These patterns come from one point in time, with no history per customer. We can't prove that add-ons *cause* customers to stay. They may just be a sign of customers who were happy anyway.

### Business actions

- Focus retention on the **first 6–12 months**, when churn is highest.
- Build switching costs early: bundle OnlineSecurity/TechSupport into onboarding, and encourage autopay at sign-up.

---

## MonthlyCharges: weak alone, strong in combination (churners only)

From O2b (Select Rows Churn = Yes → MonthlyCharges stacked by Contract / InternetService, Scatter tenure vs MonthlyCharges).

- Rank scores MonthlyCharges low (0.020) because it is mostly a stand-in for product type: phone-only ≈ $21, DSL ≈ $58, fiber ≈ $92.
- Among the **1,869 churners**, **68.2% pay $70+** (vs 51.0% of all customers); median churner bill **$79.65**.
- Of the 1,274 high-paying churners: **96.8% have fiber**, **87.2% are month-to-month**, 47% are in their first year.
- **Fiber + month-to-month = 62.2% of all churners** (median bill $85.4). Add tenure ≤ 12 months and it is still **34.4% (643 churners)**.
- Low-paying churners (under $30, 162 people) are phone-only, and 84% of them are in their first year.
- For customers with the same tenure, a higher bill does mean more churn: new customers (0–12 months) paying $90+ churn at **76%**, vs 22% for those paying under $30.
- Churners are 26.5% of customers but **30.5% of monthly revenue (~$139k/month)**.

**Takeaway:** the high-risk profile is a **new, month-to-month, fiber customer with a bill of $70+**. A high bill hurts most when the customer is new and not locked in.

---

## Three churner segments (O6: k-Means, k = 3, on tenure + MonthlyCharges)

Silhouette for k = 2–8: 0.46 / **0.51** / 0.46 / 0.47 / 0.42 / 0.44 / 0.45, so k = 3 is the best-separated.

| Segment | Churners | Tenure | Bill | Profile | Share of lost revenue | Offer |
|---|---|---|---|---|---|---|
| **C1 New fiber, no contract** | 950 (51%) | median 7 months | $83.8 | 96% fiber, 98% month-to-month, 68% e-check, ~11% have security/support | **57%** ($79.6k/month) | First-90-days fiber onboarding, discount to move to a 1-year contract, free OnlineSecurity/TechSupport trial, autopay |
| **C2 Loyal premium** | 454 (24%) | avg 47.6 months | $91.9 | 86% fiber, 72% stream TV, 60% have a partner, 37% on contracts | **30%** ($41.7k) | Loyalty rewards, price review at renewal, proactive account check-in |
| **C3 New budget** | 465 (25%) | median 3 months | $38.3 | DSL 76% / phone-only 24%, 94% month-to-month | **13%** ($17.8k) | Low-cost automated welcome and check-in, cheap starter bundle |

**Takeaway:** C1 is half the churners and more than half the lost revenue. That's where the retention budget should go first.

---

## ⚠ Fairness flag: personal columns

Four columns describe the **person**, not the service. If the model leans on them, its mistakes (false alarms) can fall unevenly on one group.

| Column | Churn rate (group vs other) | Protected? | Risk |
|---|---|---|---|
| **SeniorCitizen** | 41.7% vs 23.6% | Yes (age) | **Main check.** The model will learn "senior = risky" |
| gender | 26.9% vs 26.2% | Yes | Low: no gap for the model to learn |
| **Dependents** | none 31.3% vs has 15.5% | Sometimes (family status) | **Proxy for age**: only 8% of seniors have dependents vs 34% of non-seniors |
| Partner | none 33.0% vs has 19.7% | Sometimes (family status) | Moderate gap, included for completeness |

**Decision:** keep all four in the model, because removing SeniorCitizen alone would not remove age (Dependents carries it). **Measure** the false-alarm rate and catch rate for each group on the TEST predictions in Colab C3.

**Where it lives:** Orange: amber "⚠ Fairness flag" note plus Distributions of Dependents and Partner in O2. Colab: notebook intro and C3.

---

## Profit by cutoff (Colab C2)

Base assumptions (labelled, adjustable): margin 30% of the bill, 12-month horizon, $50 offer, 30% success rate. Applied to Orange's LR predictions on the 1,408 TEST customers.

| Policy | Targeted | Churners reached | False alarms | Profit |
|---|---|---|---|---|
| Target everyone | 1,408 | 374 | 1,034 | **−$40,756** |
| Orange default 0.50 | 272 | 188 | 84 | $2,991 |
| **Best cutoff 0.57** | 205 | 151 | 54 | **$3,397** |

- **Break-even success rate** at the best cutoff is **22.5%**: the offer must keep about 1 in 4.5 targeted churners just to pay for itself.
- **The margins are thin.** At a 30% margin, a 10% success rate or a $100 offer means no cutoff makes money.
- **The cutoff is a business decision.** The more a saved customer is worth, the lower the cutoff should be (50% margin, 30% success → 0.47, $14.7k).

---

## Fairness results (Colab C3, cutoff 0.57, TEST customers)

| Column | More false alarms for | Stayers wrongly flagged | Ratio | Verdict |
|---|---|---|---|---|
| SeniorCitizen | Seniors | 18.1% vs 3.4% | 5.3× | **FLAG** |
| Dependents | No dependents | 7.9% vs 0.5% | 15.8× | **FLAG** |
| Partner | No partner | 8.4% vs 2.4% | 3.5× | **FLAG** |
| gender | Female | 5.7% vs 4.7% | 1.2× | ok |

- **Per flag, the model is equally right for every group** (precision about 73–74%). But it is **more suspicious** of seniors, single customers and customers without dependents, because they really do churn more. With different churn rates you can't have equal precision and equal false-alarm rates at once.
- **Equalising with a senior-only cutoff (0.74) has a cost:** the senior catch rate falls from 61.6% to 20.2% and profit falls 22%. It is also age-based treatment, so it needs legal review.
- **Recommendation:** keep one cutoff, but make the action harmless: soft, opt-in offers (no pressure calls), human review of senior flags, and false-alarm rates tracked by group in every campaign.

## Trial design (Colab C4, simulated)

- **Top-risk TEST customers** (prob ≥ 0.57): 205, churn 73.7%, randomised into 102 treated vs 103 control.
- **With no real offer:** 72.5% vs 74.8% churn, p = 0.72, so **no detectable effect.**
- **Power caveat:** a trial of ~100 per arm only reliably detects an offer that saves **≥ 25%** of churners. It misses a real 10% effect **78%** of the time.
- **Size the trial first:** ~606 per arm for a 10% effect, ~160 per arm for 20%. Run it on the whole base's top-risk group, not a sample.
- **Takeaway:** never conclude "the offer doesn't work" from a small trial.
