CELLS = [
('md', r'''
# NUS Telco Churn: Colab companion to the Orange workflow

This notebook supports the Orange workflow (`churn_final.ows`) with four checks Orange can't easily show:

| Part | Question |
|---|---|
| **C1** | What is wrong with the course's Day 2 churn code, and how much do the fixes change AUC? |
| **C2** | Which probability cutoff makes the most profit, and how often must a retention offer work to break even? |
| **C3** | Is the model fair across the four personal columns: **SeniorCitizen** (age, the main check), **gender**, **Dependents** (also a proxy for age) and **Partner**? We compare the false-positive rate and catch rate by group. |
| **C4** | What would an Orange Belgium-style trial show (top-risk treated vs control)? |

Each part starts with a **WHY / HOW / OUTCOME** cell.

**Data:** C1 uses `churn.csv`, the same raw file as Orange. C2–C4 use **`o5_test_predictions.csv`**, exported from the Orange workflow (O5 Predictions → Save Data). It holds the chosen Logistic Regression's churn probability for the **1,408 TEST customers** (AUC 0.847, the same as O5), so every number here matches the Orange results.

**⚠ Fairness flag:** four columns describe the person, not the service. SeniorCitizen (churn 41.7% vs 23.6%) and gender (26.9% vs 26.2%) are protected traits. Dependents (31.3% vs 15.5%) and Partner (33.0% vs 19.7%) are family status. Dependents is also a **proxy for age** (only 8% of seniors have dependents vs 34% of non-seniors). They stay in the model and are measured in C3.

**To run in Colab:** upload `churn.csv` and `o5_test_predictions.csv`, then *Runtime → Run all*.
'''),
('code', r'''
import os, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, roc_auc_score

# Works in Colab (/content/churn.csv) and locally (project folder)
for path in ['churn.csv', '/content/churn.csv', '../Project/churn.csv']:
    if os.path.exists(path):
        DATA = path
        break
raw = pd.read_csv(DATA)
print(f"Loaded {DATA}: {raw.shape[0]:,} rows x {raw.shape[1]} columns; churn rate {(raw.Churn=='Yes').mean():.1%}")
'''),
('md', r'''
---
## C1 · Three bugs in the course's Day 2 churn code

**WHY:** Day 2 Part 1 (`2_Supervised_Code.ipynb`) builds a kNN churn model on the same `churn.csv`. Its data preparation has three mistakes that our Orange workflow avoids (O1: skip TotalCharges; O4: keep InternetService, one-hot encode, judge on AUC). Here we measure what each mistake actually costs.

**HOW:** We copy the course pipeline exactly (map Churn to 1/0 → drop 7 columns → LabelEncoder → `fillna(mean)` → 80/20 split, `random_state=42` → StandardScaler → kNN, k = 5), then switch on the fixes one at a time, cumulatively:

| Fix | Bug in the course code | Fix applied |
|---|---|---|
| 1 | `TotalCharges` is text (11 blank values), so `LabelEncoder` turns about 6,500 amounts into arbitrary alphabetical codes, and `fillna` does nothing | Convert to a number; blanks → 0 (all 11 have tenure 0) |
| 2 | `InternetService` (only 3 values, #4 in our Orange Rank) is dropped as having "too many categories", along with 5 other columns | Keep every column except `customerID` |
| 3 | `LabelEncoder` gives nominal categories a fake order (Contract 0/1/2, PaymentMethod 0–3), which kNN then measures as distance | One-hot encode instead |

The course reports **accuracy only**. We add **AUC**, which isn't fooled by the 26.5% / 73.5% class split. Because one split can be lucky, we repeat everything on 10 random splits.

**OUTCOME:** On the course's own split, AUC rises **0.767 → 0.775 → 0.779 → 0.781** as the fixes are added. Averaged over 10 splits, though, the change is **0.767 → 0.770**, smaller than the split-to-split noise (SD ≈ 0.013). So the fixes make the pipeline *correct* but barely change kNN's score. The big gain comes from tuning, not bug-fixing: **k = 5 → k = 50 lifts AUC to 0.825** on average (0.845 on the course split), and it levels off after that (k = 100: 0.826). That is in line with our tuned Orange kNN (k = 50: 0.836 validation / 0.830 test). Lesson: fix the data so the model means something, then tune it on validation and judge it with AUC.
'''),
('code', r'''
# Evidence for each bug, straight from the raw data
tc = raw['TotalCharges']
print("Bug 1: TotalCharges dtype =", tc.dtype, "| blank strings:", (tc.str.strip() == '').sum(),
      "| NaN values seen by fillna:", tc.isna().sum())
codes = LabelEncoder().fit(tc).classes_
print("        LabelEncoder order (first 5 codes):", list(codes[:5]), " ← text order, not money order")
print("Bug 2: InternetService has", raw.InternetService.nunique(), "values:", sorted(raw.InternetService.unique()),
      "| churn rate by value:", raw.groupby('InternetService').Churn.apply(lambda s: f"{(s=='Yes').mean():.1%}").to_dict())
print("Bug 3: Contract label codes:", dict(enumerate(LabelEncoder().fit(raw.Contract).classes_)))
print("        PaymentMethod label codes:", dict(enumerate(LabelEncoder().fit(raw.PaymentMethod).classes_)))
'''),
('code', r'''
COURSE_DROP = ['customerID', 'gender', 'PhoneService', 'MultipleLines', 'InternetService', 'StreamingTV', 'StreamingMovies']

def course_pipeline(fix1=False, fix2=False, fix3=False):
    """The Day 2 churn preparation, with optional fixes. Returns X, y."""
    d = raw.copy()
    d['Churn'] = d['Churn'].map({'Yes': 1, 'No': 0})
    if fix1:   # TotalCharges as a real number
        d['TotalCharges'] = pd.to_numeric(d['TotalCharges'], errors='coerce').fillna(0)
    d = d.drop(columns=['customerID'] if fix2 else COURSE_DROP)
    cat = list(d.select_dtypes(exclude=['int', 'float']).columns)
    if fix3:   # one-hot instead of label codes
        d = pd.get_dummies(d, columns=cat, dtype=float)
    else:
        le = LabelEncoder()
        d[cat] = d[cat].apply(lambda col: le.fit_transform(col))
    d = d.fillna(d.mean())
    return d.drop(columns=['Churn']), d['Churn']

def knn_scores(X, y, seed=42, k=5):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=seed)
    sc = StandardScaler(); X_tr = sc.fit_transform(X_tr); X_te = sc.transform(X_te)
    m = KNeighborsClassifier(n_neighbors=k).fit(X_tr, y_tr)
    return accuracy_score(y_te, m.predict(X_te)), roc_auc_score(y_te, m.predict_proba(X_te)[:, 1])

STEPS = [('Course code (before)', dict()),
         ('+ Fix 1: TotalCharges as number', dict(fix1=True)),
         ('+ Fix 2: keep InternetService etc.', dict(fix1=True, fix2=True)),
         ('+ Fix 3: one-hot encoding', dict(fix1=True, fix2=True, fix3=True))]

rows = []
for name, fx in STEPS:
    X, y = course_pipeline(**fx)
    acc, auc = knn_scores(X, y)                                   # the course split (random_state=42)
    aucs = [knn_scores(X, y, seed=s)[1] for s in range(10)]        # 10 different splits
    rows.append({'Step': name, 'Features': X.shape[1], 'Accuracy (course split)': round(acc, 3),
                 'AUC (course split)': round(auc, 3), 'AUC mean of 10 splits': round(np.mean(aucs), 3),
                 'AUC SD': round(np.std(aucs), 3)})
c1 = pd.DataFrame(rows)
R_C1 = c1.to_dict('records')
display(c1)
'''),
('code', r'''
# Fix 3 on its own: one-hot WITHOUT fixing TotalCharges explodes it into thousands of columns
X_bad, y_bad = course_pipeline(fix3=True)
print(f"One-hot with TotalCharges still text: {X_bad.shape[1]:,} columns, AUC = {knn_scores(X_bad, y_bad)[1]:.3f}")
print("→ The fixes depend on each other: TotalCharges must be a number before one-hot encoding.")
'''),
('code', r'''
# Bonus: the biggest lever is not a bug, it's the untuned k = 5
X, y = course_pipeline(fix1=True, fix2=True, fix3=True)
bonus = pd.DataFrame([{'k': k, 'AUC (course split)': round(knn_scores(X, y, k=k)[1], 3),
                       'AUC mean of 10 splits': round(np.mean([knn_scores(X, y, seed=s, k=k)[1] for s in range(10)]), 3)}
                      for k in (5, 15, 25, 50, 100)])
R_C1_K = bonus.to_dict('records')
display(bonus)

fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
ax[0].bar(range(4), c1['AUC mean of 10 splits'], yerr=c1['AUC SD'], color=['#999999', '#1F77B4', '#1F77B4', '#1F77B4'], capsize=4)
ax[0].scatter(range(4), c1['AUC (course split)'], color='#D62728', zorder=3, label='course split (seed 42)')
ax[0].set_xticks(range(4)); ax[0].set_xticklabels(['Before', '+Fix 1', '+Fix 1-2', '+Fix 1-3']); ax[0].set_ylim(0.70, 0.86)
ax[0].set_ylabel('kNN AUC (k = 5)'); ax[0].set_title('The 3 fixes: correct, but a small gain'); ax[0].legend(loc='lower right')
ax[1].plot(bonus['k'], bonus['AUC mean of 10 splits'], marker='o', color='#FF7F0E')
ax[1].set_xlabel('k (neighbours)'); ax[1].set_ylabel('AUC, mean of 10 splits'); ax[1].set_ylim(0.70, 0.86)
ax[1].set_title('Tuning k is the big lever'); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.show()
'''),
]

CELLS += [
('md', r'''
---
## C2 · Profit on margin across cutoffs, and the break-even success rate

**WHY:** Orange flags a customer as a churner when the probability is ≥ 0.50. That is a statistics default, not a business decision. Every customer we target costs an offer. Only churners who are actually saved bring money back, and every false alarm wastes an offer on someone who would have stayed. The right cutoff is the one that makes the most **profit on margin**.

**HOW:** We use the 1,408 TEST predictions from the chosen Logistic Regression (O5, exported from Orange).
Profit = success rate × Σ (bill × margin × 12 months) over targeted *real* churners − offer cost × number targeted.
Base assumptions (labelled, easy to change): **margin 30% of the bill, 12-month horizon, $50 offer, 30% success rate.** We try every cutoff from 0.05 to 0.95. The **break-even success rate** is offer spend ÷ margin at stake among the targeted churners, i.e. how often the offer must work just to cover its cost. Then a sensitivity grid varies margin, success rate and offer cost.

**OUTCOME:**
* **Targeting everyone loses $40,756**: 1,034 of the 1,408 offers go to customers who were staying anyway.
* **Orange's default 0.50 cutoff makes $2,991** (272 targeted, 188 churners reached).
* **The best cutoff, 0.57, makes $3,397**: 14% more, with 25% fewer offers (205 targeted, 151 churners, 54 false alarms).
* **Break-even success rate:** 22.5% at the best cutoff (24.6% at 0.50, 71.2% if we target everyone). The offer must keep at least about **1 in 4.5** targeted churners for the campaign to pay.
* **The assumptions drive the answer.** At a 30% margin, if the offer works only 10% of the time, or costs $100 at 30% success, **no cutoff makes money**. At a 50% margin and 30% success, the best cutoff drops to 0.47 and profit rises to $14,661. The more a saved customer is worth, the lower (more generous) the cutoff.
* The TEST set is 20% of customers, so the whole base is roughly **×5** (base case ≈ $17k).

**Lesson:** the model's job is to *rank* customers by risk (AUC 0.847). The *cutoff* is a business decision made from margin, offer cost and success rate, and it should be re-checked when those change.
'''),
('code', r'''
# The chosen model's TEST predictions, exported from Orange (O5 Predictions → Save Data)
for path in ['o5_test_predictions.csv', '/content/o5_test_predictions.csv']:
    if os.path.exists(path):
        preds = pd.read_csv(path)
        break
y    = (preds['Churn'] == 'Yes').values                    # did the customer actually churn?
prob = preds['O4 Logistic Regression (Yes)'].values        # model's churn probability
bill = preds['MonthlyCharges'].values
print(f"{len(preds):,} TEST customers, {y.sum()} churners | AUC = {roc_auc_score(y, prob):.3f} (same as Orange O5)")

# ---- Business assumptions (change these to match the company) ----
MARGIN_RATE  = 0.30   # profit margin on the monthly bill (profit is on MARGIN, not revenue)
HORIZON      = 12     # months of margin kept when a churner is saved
OFFER_COST   = 50     # $ cost of the retention offer, paid for EVERY customer we target
SUCCESS_RATE = 0.30   # share of targeted real churners who stay because of the offer
'''),
('code', r'''
def campaign(cutoff, success=SUCCESS_RATE, cost=OFFER_COST, margin=MARGIN_RATE, horizon=HORIZON):
    """Target everyone with prob >= cutoff. Saved churners keep paying margin for `horizon` months.
    Everyone targeted (true churner or not) costs `cost`. Non-churners would have stayed anyway."""
    target = prob >= cutoff
    value_saved = success * (bill[target & y] * margin * horizon).sum()
    spend = cost * target.sum()
    return dict(cutoff=cutoff, targeted=int(target.sum()), churners_reached=int((target & y).sum()),
                false_alarms=int((target & ~y).sum()), value_saved=round(value_saved), offer_spend=round(spend),
                profit=round(value_saved - spend),
                breakeven_success=round(spend / (bill[target & y] * margin * horizon).sum(), 3) if (target & y).any() else np.nan)

cutoffs = np.round(np.arange(0.05, 0.96, 0.01), 2)
curve = pd.DataFrame([campaign(c) for c in cutoffs])
best = curve.loc[curve.profit.idxmax()]
default = curve.loc[curve.cutoff == 0.50].iloc[0]
everyone = campaign(0.0)

summary = pd.DataFrame([dict(Policy='Target everyone', **everyone),
                        dict(Policy="Orange default cutoff 0.50", **default.to_dict()),
                        dict(Policy=f"Best cutoff {best.cutoff:.2f}", **best.to_dict())]).set_index('Policy')
R_C2 = summary.reset_index().to_dict('records')
display(summary[['targeted', 'churners_reached', 'false_alarms', 'value_saved', 'offer_spend', 'profit', 'breakeven_success']])
'''),
('code', r'''
fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
ax[0].plot(curve.cutoff, curve.profit, color='#1F77B4')
ax[0].axhline(0, color='grey', lw=.8)
ax[0].axvline(0.5, color='grey', ls=':', label='Orange default 0.50')
ax[0].scatter([best.cutoff], [best.profit], color='#D62728', zorder=3, label=f'best {best.cutoff:.2f}: ${best.profit:,.0f}')
ax[0].set_xlabel('Cutoff (target if churn probability ≥ cutoff)'); ax[0].set_ylabel('Profit on margin ($, 1,408 customers)')
ax[0].set_title(f'Profit by cutoff (margin {MARGIN_RATE:.0%}, {HORIZON} mo, offer ${OFFER_COST}, success {SUCCESS_RATE:.0%})')
ax[0].legend(); ax[0].grid(alpha=.3)
ax[1].plot(curve.cutoff, curve.breakeven_success, color='#FF7F0E')
ax[1].axhline(SUCCESS_RATE, color='#2CA02C', ls='--', label=f'assumed success {SUCCESS_RATE:.0%}')
ax[1].set_xlabel('Cutoff'); ax[1].set_ylabel('Break-even success rate')
ax[1].set_title('How often the offer must work just to break even'); ax[1].legend(); ax[1].grid(alpha=.3)
ax[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.0%}'))
plt.tight_layout(); plt.show()
'''),
('code', r'''
# Sensitivity: the best cutoff depends on the business numbers, not on the model
rows = []
for margin in (0.30, 0.50, 1.00):
    for success in (0.10, 0.20, 0.30, 0.40):
        for cost in (25, 50, 100):
            c = pd.DataFrame([campaign(k, success, cost, margin) for k in cutoffs])
            b = c.loc[c.profit.idxmax()]
            rows.append(dict(margin=int(margin*100), success=int(success*100), offer_cost=cost,
                             best_cutoff=b.cutoff if b.profit > 0 else 'none (lose money)',
                             max_profit=max(int(b.profit), 0), targeted=int(b.targeted) if b.profit > 0 else 0))
sens = pd.DataFrame(rows)
R_C2_SENS = sens.to_dict('records')
for value, label in [('max_profit', 'max profit ($)'), ('best_cutoff', 'best cutoff')]:
    t = sens.pivot_table(index=['margin', 'success'], columns='offer_cost', values=value, aggfunc='first')
    t.index = [f'margin {m}%, success {s}%' for m, s in t.index]
    display(t.rename(columns=lambda c: f'{label}, offer ${c}'))
'''),
]
