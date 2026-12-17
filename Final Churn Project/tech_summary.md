# Tech Summary: NUS Telco Churn Project

## 1. Data
- **Size:** 7,043 customers with 18 features each; **26.5% churned**.
- **TotalCharges was dropped:** it is stored as text, has 11 blanks, and is ≈ tenure × MonthlyCharges (r = 0.9996).
- **Single snapshot:** there is no history per customer, so the data shows patterns, not causes.

## 2. Pipeline
- **Split:** 60/20/20 (train 4,226 / validation 1,409 / test 1,408), stratified, seed 42.
- **Preprocessing:** one-hot encoding + normalisation, passed to LR, kNN, SVM and NN as a **preprocessor recipe**. It is fitted on the training data only, so there is no leakage. The Tree gets none, because it handles categories directly and isn't affected by scale.
- **Model selection** used validation only. The **test set was used once**.

## 3. Models (AUC)
| Model | Validation | Test |
|---|---|---|
| **Logistic Regression (chosen)** | **0.852** | 0.847 |
| Neural Network | 0.848 | 0.847 |
| SVM | 0.840 | 0.839 |
| Decision Tree | 0.837 | 0.827 |
| kNN | 0.836 | 0.830 |

- **The data sets the limit, not the algorithm:** all five models fall within about 0.02 of each other.
- **LR was chosen** because it is best on validation and the most explainable. NN's test lead (0.0005) is noise.

## 4. Tuning
- **46 runs in total**, all scored on validation.
- **LR:** L2 with C = 0.01 is best. All 7 settings fall within 0.001 AUC.
  - A post-hoc test check confirms the same ranking.
- **NN:** 1 hidden layer of 16 neurons (753 parameters), stopping after 196 epochs.
  - Deeper networks overfit: 64-64-64 reaches 0.995 on training but 0.767 on validation.
- **C1 (Colab):** tuning gives far more than preparation does.
  - Preparation: kNN 0.761 → 0.764.
  - Tuning k: 0.822.

## 5. Performance (LR, cutoff 0.50, test)
- **Accuracy 80.8%**, against a 73.4% baseline from always predicting "no churn".
- **Precision 69.1%** and **recall 50.3%**.
- Confusion matrix: TN 950, FP 84, FN 186, TP 188.

## 6. Cutoff (C2)
- **Search:** a grid of cutoffs from 0.05 to 0.95, keeping the one with maximum profit.
- **Best cutoff: 0.57:** 205 targeted, 151 real churners, 54 false alarms, profit $3,397.
- **The result depends on placeholder assumptions:** 30% margin, $50 offer, 30% success rate, 12-month horizon.
- **The break-even success rate is 22.5%.**

## 7. Segments (O6)
- **Method:** k-Means on churners only (tenure + MonthlyCharges, normalised).
- **k = 3** has the best silhouette score (0.513).
- **Largest segment:** new fiber customers with no contract (51% of churners, 57% of lost revenue).

## 8. Fairness (C3, cutoff 0.57)
- **Precision is about equal across groups** (~73%).
- **False-alarm rates are not:**
  - seniors 5.3×
  - no dependents 15.8×
  - no partner 3.5×
  - gender is fine.
- **The 95% confidence intervals don't overlap**, so the gaps are real.
- **Dependents is a proxy for age**, so dropping SeniorCitizen alone would not remove the age effect.

## 9. Trial design (C4, simulated)
- **About 100 per arm is too small:** it misses a real 10% effect 78% of the time.
- **About 600 per arm is needed** for 80% power.
- A simulation of 2,000 trials matches the analytical power calculation.

## Bottom line
The pipeline is clean and leak-free, and the Logistic Regression is stable and explainable (**AUC 0.847**). The remaining uncertainty lies in the **business numbers**, not the model, and only a properly sized randomised trial can resolve it.
