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

**To run in Colab:** *Runtime → Run all*. If `churn.csv` or `o5_test_predictions.csv` isn't uploaded yet, the notebook asks you to upload it (both are in the GitHub repo: `Project/churn.csv` and `Final Churn Project/o5_test_predictions.csv`).
'''),
('code', r'''
import os, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, roc_auc_score

import glob, fnmatch

def find_data(name, pattern):
    """Find a data file locally or in Colab; in Colab, ask for an upload if it isn't there yet."""
    places = [name, f'/content/{name}', f'../Project/{name}', f'Project/{name}', f'../{name}',
              f'/content/drive/MyDrive/{name}']
    for path in places:
        if os.path.exists(path):
            return path
    for root in ('.', '..', '/content'):                     # e.g. 'churn (1).csv' or a sub-folder
        hits = sorted(glob.glob(os.path.join(root, '**', pattern), recursive=True))
        if hits:
            return hits[0]
    try:
        from google.colab import files                       # running in Colab: upload it now
        print(f"Please upload {name}")
        uploaded = files.upload()
        match = [f for f in uploaded if fnmatch.fnmatch(f, pattern)]
        if match:
            return match[0]
    except ImportError:
        pass
    raise FileNotFoundError(f"{name} not found: upload it to Colab (Files panel) or place it next to this notebook.")

DATA = find_data('churn.csv', 'churn*.csv')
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
preds = pd.read_csv(find_data('o5_test_predictions.csv', 'o5_test_predictions*.csv'))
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

CELLS += [
('md', r'''
---
## C3 · Fairness: does the model's error fall more on some groups?

**WHY:** A model can be accurate overall and still make most of its mistakes on one group. A **false alarm** means a happy customer gets treated as a leaver: retention calls, offers, pressure. Fairness is a Responsible AI principle (Day 1 slide 45). Age is a protected trait, and the O2 fairness flag showed that **Dependents is a proxy for age**.

**HOW:** On the 1,408 TEST predictions, at the 0.50 default and C2's best cutoff (0.57), for both groups of SeniorCitizen, gender, Dependents and Partner:
* the **false-alarm rate** (share of *stayers* wrongly flagged, FPR, with a 95% confidence interval)
* the **catch rate** (share of churners flagged, TPR)
* precision and AUC.

An FPR ratio above 1.25 between two groups = **FLAG**. Then a **mitigation test**: a separate, higher cutoff for seniors so their false-alarm rate matches everyone else's.

**OUTCOME** (cutoff 0.57):
* **Seniors:** 18.1% of senior stayers are wrongly flagged vs 3.4% of non-seniors (**5.3×**; 3.7× at 0.50). The 95% intervals don't overlap (12.4–25.7% vs 2.4–4.8%), so this is real, not noise.
* **No dependents:** 7.9% vs 0.5% (**15.8×**). **No partner:** 8.4% vs 2.4% (**3.5×**). **Gender:** 5.7% vs 4.7% (1.2×, **ok**).
* **Why:** these groups really do churn more (seniors 43.8% vs 23.3% in TEST), so the model scores them higher. **Precision is almost equal** (72.6% vs 74.4%): when the model flags a senior, it is right as often as for anyone else. So it is *equally trustworthy per flag* but *more suspicious of seniors*. When churn rates differ between groups, you cannot have equal precision *and* equal false-alarm rates at the same time; the business has to choose which one matters.
* **Mitigation:** a senior cutoff of 0.74 equalises false alarms (3.1% vs 3.4%), but it catches only **20.2%** of senior churners instead of 61.6%, and profit falls from **$3,397 to $2,653 (−22%)**. A separate cutoff by age is itself age-based treatment, so it needs legal review.
* **Recommendation:** keep one cutoff, but make the *action* harmless for anyone wrongly flagged: soft, opt-in offers (no pressure calls), human review of senior flags, and track false-alarm rates by group in every campaign.
'''),
('code', r'''
from statsmodels.stats.proportion import proportion_confint

GROUPS = {'SeniorCitizen': {0: 'Not senior', 1: 'Senior'},
          'gender': {'Female': 'Female', 'Male': 'Male'},
          'Dependents': {'No': 'No dependents', 'Yes': 'Has dependents'},
          'Partner': {'No': 'No partner', 'Yes': 'Has partner'}}

def group_metrics(cutoff):
    flag = prob >= cutoff
    rows = []
    for col, names in GROUPS.items():
        for val, name in names.items():
            m = (preds[col] == val).values
            stay, churn = m & ~y, m & y
            fp, tp = (flag & stay).sum(), (flag & churn).sum()
            lo, hi = proportion_confint(fp, stay.sum(), method='wilson')
            rows.append({'cutoff': cutoff, 'column': col, 'group': name, 'customers': int(m.sum()),
                         'actual churn': round(y[m].mean(), 3), 'flagged': round(flag[m].mean(), 3),
                         'FALSE-ALARM rate (FPR)': round(fp / stay.sum(), 3), 'FPR 95% CI': f'{lo:.3f}–{hi:.3f}',
                         'CATCH rate (TPR)': round(tp / churn.sum(), 3),
                         'precision': round(tp / max(flag[m].sum(), 1), 3), 'AUC': round(roc_auc_score(y[m], prob[m]), 3)})
    return pd.DataFrame(rows)

fair = pd.concat([group_metrics(0.50), group_metrics(float(best.cutoff))])
R_C3 = fair.to_dict('records')
display(fair.set_index(['cutoff', 'column', 'group']))
'''),
('code', r'''
# Disparity: ratio of false-alarm rates between the two groups of each column (1.0 = equal).
# Rule of thumb used here: a ratio above 1.25 (or below 0.8) is worth flagging.
disp = []
for cutoff, d in fair.groupby('cutoff'):
    for col, g in d.groupby('column', sort=False):
        a, b = g.iloc[0], g.iloc[1]
        hi, lo = (a, b) if a['FALSE-ALARM rate (FPR)'] >= b['FALSE-ALARM rate (FPR)'] else (b, a)
        ratio = hi['FALSE-ALARM rate (FPR)'] / max(lo['FALSE-ALARM rate (FPR)'], 1e-9)
        disp.append({'cutoff': cutoff, 'column': col, 'more false alarms for': hi['group'],
                     'FPR': f"{hi['FALSE-ALARM rate (FPR)']:.1%} vs {lo['FALSE-ALARM rate (FPR)']:.1%}",
                     'FPR ratio': round(ratio, 1),
                     'catch rate': f"{hi['CATCH rate (TPR)']:.1%} vs {lo['CATCH rate (TPR)']:.1%}",
                     'precision': f"{hi['precision']:.1%} vs {lo['precision']:.1%}",
                     'verdict': 'FLAG' if ratio > 1.25 else 'ok'})
disp = pd.DataFrame(disp)
R_C3_DISP = disp.to_dict('records')
display(disp.set_index(['cutoff', 'column']))

fig, ax = plt.subplots(figsize=(10, 3.6))
d = fair[fair.cutoff == float(best.cutoff)]
colors = ['#D62728' if g in ('Senior', 'No dependents', 'No partner') else '#1F77B4' for g in d.group]
ax.bar(range(len(d)), d['FALSE-ALARM rate (FPR)'], color=colors)
ax.set_xticks(range(len(d))); ax.set_xticklabels(d.group, rotation=20)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.1%}'))
ax.set_ylabel('Stayers wrongly flagged'); ax.grid(axis='y', alpha=.3)
ax.set_title(f'False-alarm rate by group (cutoff {best.cutoff:.2f}): seniors, no-dependents and no-partner customers get far more')
plt.tight_layout(); plt.show()
'''),
('code', r'''
# Mitigation test: give seniors a higher cutoff so their false-alarm rate matches non-seniors.
# (Shown to quantify the trade-off. A separate cutoff by age is itself age-based treatment, so check this with legal first.)
senior = (preds['SeniorCitizen'] == 1).values
base_c = float(best.cutoff)
target_fpr = ((prob >= base_c) & ~y & ~senior).sum() / (~y & ~senior).sum()
grid = np.round(np.arange(base_c, 0.96, 0.01), 2)
sen_c = next(c for c in grid if ((prob >= c) & ~y & senior).sum() / (~y & senior).sum() <= target_fpr)

def policy(flag):
    tgt = flag
    profit = SUCCESS_RATE * (bill[tgt & y] * MARGIN_RATE * HORIZON).sum() - OFFER_COST * tgt.sum()
    sfpr = (tgt & ~y & senior).sum() / (~y & senior).sum(); stpr = (tgt & y & senior).sum() / (y & senior).sum()
    return dict(targeted=int(tgt.sum()), profit=round(profit), senior_FPR=round(sfpr, 3), senior_catch_rate=round(stpr, 3),
                nonsenior_FPR=round(target_fpr, 3))

same = policy(prob >= base_c)
split = policy(np.where(senior, prob >= sen_c, prob >= base_c))
mitig = pd.DataFrame([dict(policy=f'One cutoff {base_c:.2f} for everyone', **same),
                      dict(policy=f'Seniors {sen_c:.2f}, others {base_c:.2f}', **split)]).set_index('policy')
R_C3_MIT = mitig.reset_index().to_dict('records')
display(mitig)
'''),
('md', r'''
---
## C4 · Orange Belgium-style trial: top-risk treated vs control (simulated)

**WHY:** The model predicts *who* will leave. It does **not** prove that an offer makes them stay. Some top-risk customers leave whatever you do, and some would have stayed anyway. Only a **randomised trial** (treated vs control) measures the offer's real effect. This follows the Orange Belgium-style design in the brief: treat top-risk customers and compare them with a random control group. The course materials don't give details of the real study, so this is a **simulation on our data**.

**HOW:**
1. Take the **205 TEST customers with churn probability ≥ 0.57** (C2's best cutoff; actual churn 73.7%).
2. Randomly split them 50/50 (seed 42): 102 treated, 103 control.
3. This data has no offer in it, so the comparison shows what a *null result* looks like. Two-proportion z-test and 95% confidence interval.
4. **Power check:** how big must the effect, or the trial, be to detect it? Then 2,000 simulated trials in which the offer truly saves 0–30% of churners.

**OUTCOME:**
* Treated **72.5%** vs control **74.8%** churn: a difference of −2.2 points, 95% CI −14.1 to +9.8, **p = 0.72 → no detectable effect.**
* **Power caveat:** with about 100 per arm, the trial reliably (80%) detects only an offer that saves **≥ 25% of churners** (73.7% → 55.1%). If the offer really saves 10%, this trial **misses it 78% of the time** (it detects only 22%). At 5%, it detects 9%.
* Detecting a 10% effect needs about **606 customers per arm**, i.e. ~1,200 top-risk customers, roughly the whole base's top-risk group (~1,025). A 5% effect needs **2,341 per arm**.
* C2's break-even success rate (≥ 22.5%) sits right at the edge of what this trial can see.

**Lesson:** "no detectable effect" from a small trial ≠ "the offer doesn't work". Size the trial *before* running it, run it on the whole top-risk base, and only then decide.
'''),
('code', r'''
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

# 1) The trial: take the top-risk customers (C2's best cutoff) and randomly split them 50/50
top = np.where(prob >= best.cutoff)[0]
rng = np.random.default_rng(42)
perm = rng.permutation(top)
treated, control = perm[: len(perm) // 2], perm[len(perm) // 2:]
p0 = y[top].mean()
print(f"Top-risk group: {len(top)} customers (prob ≥ {best.cutoff:.2f}), churn rate {p0:.1%}")
print(f"Randomised: treated {len(treated)}, control {len(control)}")

# 2) No offer was actually sent in this data, so the 'treated' arm got nothing: this shows what a NULL result looks like
ct, cc = y[treated].sum(), y[control].sum()
z, pval = proportions_ztest([ct, cc], [len(treated), len(control)])
lo, hi = confint_proportions_2indep(ct, len(treated), cc, len(control))
trial = pd.DataFrame([{'arm': 'Treated (offer)', 'customers': len(treated), 'churned': int(ct), 'churn rate': round(ct / len(treated), 3)},
                      {'arm': 'Control (no offer)', 'customers': len(control), 'churned': int(cc), 'churn rate': round(cc / len(control), 3)}]).set_index('arm')
display(trial)
print(f"Difference (treated − control) = {ct/len(treated) - cc/len(control):+.1%}, 95% CI {lo:+.1%} to {hi:+.1%}, p = {pval:.2f}")
print("→ No detectable effect (p > 0.05). But see the power check below: 'no detectable effect' ≠ 'no effect'.")
R_C4_TRIAL = dict(n_top=int(len(top)), p0=float(p0), treated=int(len(treated)), control=int(len(control)),
                  churn_t=float(ct/len(treated)), churn_c=float(cc/len(control)), p=float(pval), ci=[float(lo), float(hi)])
'''),
('code', r'''
# 3) Power caveat: how big must the effect (or the trial) be to see it?
power = NormalIndPower()
n_arm = len(treated)
rows = []
for s in (0.05, 0.10, 0.20, 0.30):               # share of churners the offer saves
    p1 = p0 * (1 - s)
    h = proportion_effectsize(p0, p1)
    pw = power.power(effect_size=h, nobs1=n_arm, alpha=0.05, ratio=len(control) / n_arm)
    need = power.solve_power(effect_size=h, power=0.8, alpha=0.05, ratio=1.0)
    rows.append({'offer saves': f'{s:.0%} of churners', 'control churn': f'{p0:.1%}', 'treated churn': f'{p1:.1%}',
                 f'power with {n_arm} per arm': f'{pw:.0%}', 'customers needed per arm (80% power)': int(np.ceil(need))})
pw_tab = pd.DataFrame(rows)
R_C4_POWER = pw_tab.to_dict('records')
display(pw_tab)

# Smallest effect this trial could reliably detect (80% power)
h_min = power.solve_power(nobs1=n_arm, power=0.8, alpha=0.05, ratio=len(control) / n_arm)
p1_min = np.sin(np.arcsin(np.sqrt(p0)) - h_min / 2) ** 2
R_C4_MDE = dict(h=float(h_min), p1=float(p1_min), saves=float(1 - p1_min / p0))
print(f"With {n_arm} per arm, the trial only reliably detects a drop from {p0:.1%} to {p1_min:.1%} churn "
      f"(the offer saving ≥ {1 - p1_min/p0:.0%} of churners).")
'''),
('code', r'''
# 4) Simulation: if the offer REALLY saved X% of churners, how often would this trial say so?
def simulate(save_rate, n_sims=2000, seed=0):
    rng = np.random.default_rng(seed); hits = 0
    for _ in range(n_sims):
        perm = rng.permutation(top); t, c = perm[: len(perm) // 2], perm[len(perm) // 2:]
        yt = y[t] & (rng.random(len(t)) >= save_rate)          # each treated churner stays with prob save_rate
        _, pv = proportions_ztest([yt.sum(), y[c].sum()], [len(t), len(c)])
        hits += (pv < 0.05) and (yt.mean() < y[c].mean())
    return hits / n_sims

sim = pd.DataFrame([{'true effect: offer saves': f'{s:.0%} of churners', 'share of trials that detect it': f'{simulate(s):.0%}'}
                    for s in (0.0, 0.05, 0.10, 0.20, 0.30)])
R_C4_SIM = sim.to_dict('records')
display(sim)
'''),
]

CELLS += [
('code', r'''
# Power vs trial size: why a ~100-per-arm trial can miss a real, profitable effect
ns = np.arange(25, 1301, 25)
fig, ax = plt.subplots(figsize=(10, 3.6))
for s, col in [(0.10, '#D62728'), (0.20, '#FF7F0E'), (0.30, '#2CA02C')]:
    h = proportion_effectsize(p0, p0 * (1 - s))
    ax.plot(ns, [power.power(effect_size=h, nobs1=n, alpha=0.05) for n in ns], color=col, label=f'offer saves {s:.0%} of churners')
ax.axhline(0.8, color='grey', ls='--', lw=.8); ax.axvline(n_arm, color='black', ls=':', label=f'this trial: {n_arm} per arm')
ax.set_xlabel('Customers per arm'); ax.set_ylabel('Chance the trial detects the effect')
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.0%}')); ax.grid(alpha=.3); ax.legend(loc='lower right')
ax.set_title('Trial power: small trials miss realistic offer effects')
plt.tight_layout(); plt.show()
'''),
('md', r'''
---
## Summary for marketing

| Part | One-line answer |
|---|---|
| **C1** | The course code had 3 data bugs. Fixing them makes the model *correct* but barely changes kNN's AUC (0.767 → 0.770). Tuning k gives the real gain (→ 0.825). |
| **C2** | Don't use the 0.50 default. At a 30% margin, $50 offer and 30% success, the best cutoff is **0.57** (+$3,397 per 1,408 customers, ≈ $17k for the whole base). The offer must work **≥ 22.5%** of the time to break even. |
| **C3** | Seniors, customers without dependents and customers without a partner get **3.5–16× more false alarms** (gender is fine). Per flag the model is equally right for every group, but it is more suspicious of these groups. Use soft, opt-in offers and human review for senior flags, and monitor the gaps. |
| **C4** | A ~100-per-arm trial on top-risk customers shows **no detectable effect** (p = 0.72), but it would miss a real 10% effect **78%** of the time. Size the trial first (~600 per arm for a 10% effect) before concluding that the offer doesn't work. |
'''),
]
