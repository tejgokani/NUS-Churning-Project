"""Builds Churn_Project_Guide.pdf: the whole project explained in plain language, with FAQs.

Run:  python build_guide.py   (needs reportlab and pillow)
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, Image, PageBreak, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.fonts import addMapping

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'screenshots')
OUT = os.path.join(HERE, '..', 'Churn_Project_Guide.pdf')

# ---------- fonts (Arial has the symbols we use: ≥ × ≈ − …) ----------
FD = '/System/Library/Fonts/Supplemental/'
pdfmetrics.registerFont(TTFont('Arial', FD + 'Arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', FD + 'Arial Bold.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Italic', FD + 'Arial Italic.ttf'))
pdfmetrics.registerFont(TTFont('Arial-BoldItalic', FD + 'Arial Bold Italic.ttf'))
addMapping('Arial', 0, 0, 'Arial'); addMapping('Arial', 1, 0, 'Arial-Bold')
addMapping('Arial', 0, 1, 'Arial-Italic'); addMapping('Arial', 1, 1, 'Arial-BoldItalic')

NAVY = colors.HexColor('#1B2A41'); BLUE = colors.HexColor('#1F77B4'); TEAL = colors.HexColor('#0E7C86')
LIGHT = colors.HexColor('#EEF4FA'); FAQBG = colors.HexColor('#FFF8EC'); FAQLINE = colors.HexColor('#E8A33D')
KEYBG = colors.HexColor('#E9F6EF'); KEYLINE = colors.HexColor('#2CA02C'); GREY = colors.HexColor('#5A6270')
WARNBG = colors.HexColor('#FDEDEC'); WARNLINE = colors.HexColor('#D62728')

S = {
    'title': ParagraphStyle('title', fontName='Arial-Bold', fontSize=28, leading=34, textColor=NAVY, alignment=TA_CENTER),
    'subtitle': ParagraphStyle('subtitle', fontName='Arial', fontSize=13, leading=18, textColor=GREY, alignment=TA_CENTER),
    'h1': ParagraphStyle('h1', fontName='Arial-Bold', fontSize=17, leading=22, textColor=colors.white),
    'h2': ParagraphStyle('h2', fontName='Arial-Bold', fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=9, spaceAfter=3),
    'body': ParagraphStyle('body', fontName='Arial', fontSize=10, leading=14.2, spaceAfter=5),
    'bullet': ParagraphStyle('bullet', fontName='Arial', fontSize=10, leading=14, leftIndent=14, bulletIndent=3, spaceAfter=2.5),
    'cell': ParagraphStyle('cell', fontName='Arial', fontSize=8.8, leading=11.2),
    'cellb': ParagraphStyle('cellb', fontName='Arial-Bold', fontSize=8.8, leading=11.2, textColor=colors.white),
    'cap': ParagraphStyle('cap', fontName='Arial-Italic', fontSize=8.5, leading=11, textColor=GREY, alignment=TA_CENTER, spaceAfter=8),
    'faqh': ParagraphStyle('faqh', fontName='Arial-Bold', fontSize=11, leading=14, textColor=colors.HexColor('#9A5B00')),
    'q': ParagraphStyle('q', fontName='Arial-Bold', fontSize=9.6, leading=13, textColor=NAVY),
    'a': ParagraphStyle('a', fontName='Arial', fontSize=9.6, leading=13.2, spaceAfter=3),
    'box': ParagraphStyle('box', fontName='Arial', fontSize=9.8, leading=13.6),
    'toc1': ParagraphStyle('toc1', fontName='Arial', fontSize=10.5, leading=16, leftIndent=6),
}


class GuideDoc(BaseDocTemplate):
    def __init__(self, fn, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=17*mm,
                         title='NUS Telco Churn Project: Plain-Language Guide', author='NUS Churning Project', **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f')
        self.addPageTemplates([PageTemplate('cover', frames=[frame], onPage=lambda c, d: None),
                               PageTemplate('main', frames=[frame], onPage=self._decor)])

    def _decor(self, c, d):
        c.saveState()
        c.setFont('Arial', 8); c.setFillColor(GREY)
        c.drawString(18*mm, 10*mm, 'NUS Telco Churn Project · Plain-language guide')
        c.drawRightString(A4[0]-18*mm, 10*mm, f'Page {d.page}')
        c.setStrokeColor(colors.HexColor('#D5DCE4')); c.line(18*mm, 13*mm, A4[0]-18*mm, 13*mm)
        c.restoreState()

    def afterFlowable(self, f):
        if getattr(f, '_toc', None):
            self.notify('TOCEntry', (0, f._toc, self.page))


story = []
P = lambda t, s='body': story.append(Paragraph(t, S[s]))
H2 = lambda t: story.append(Paragraph(t, S['h2']))


def H1(num, title):
    story.append(CondPageBreak(60*mm))
    t = Table([[Paragraph(f'{num}&nbsp;&nbsp;{title}', S['h1'])]], colWidths=[174*mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), NAVY), ('LEFTPADDING', (0, 0), (-1, -1), 9),
                           ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    t._toc = f'{num}. {title}'
    story.append(t); story.append(Spacer(1, 6))


def bullets(items):
    for it in items:
        story.append(Paragraph(it, S['bullet'], bulletText='•'))
    story.append(Spacer(1, 3))


def table(rows, widths, hl=None):
    data = [[Paragraph(str(c), S['cellb'] if i == 0 else S['cell']) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1)
    st = [('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#C9D3DE')),
          ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT]),
          ('TOPPADDING', (0, 0), (-1, -1), 3.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5)]
    for r in (hl or []):
        st.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor('#FFF2B3')))
    t.setStyle(TableStyle(st))
    story.append(t); story.append(Spacer(1, 7))


def box(title, text, bg=KEYBG, line=KEYLINE):
    t = Table([[Paragraph(f'<b>{title}</b>&nbsp;&nbsp;{text}', S['box'])]], colWidths=[174*mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), bg), ('LINEBEFORE', (0, 0), (0, -1), 3.5, line),
                           ('LEFTPADDING', (0, 0), (-1, -1), 9), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    story.append(t); story.append(Spacer(1, 8))


def faq(items, title='FAQ: questions a faculty member or classmate might ask'):
    rows = [[Paragraph(title, S['faqh'])]]
    for q, a in items:
        rows.append([[Paragraph('Q. ' + q, S['q']), Paragraph(a, S['a'])]])
    t = Table(rows, colWidths=[174*mm], repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), FAQBG), ('LINEBEFORE', (0, 0), (0, -1), 3.5, FAQLINE),
                           ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 9),
                           ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                           ('LINEBELOW', (0, 1), (-1, -2), 0.3, colors.HexColor('#EBD9B8'))]))
    story.append(CondPageBreak(45*mm)); story.append(Spacer(1, 4)); story.append(t); story.append(Spacer(1, 10))


def fig(path, caption, width_mm=150):
    from PIL import Image as PI
    w, h = PI.open(path).size
    img = Image(path, width=width_mm*mm, height=width_mm*mm*h/w)
    story.append(KeepTogether([img, Spacer(1, 3), Paragraph(caption, S['cap'])]))


# ================================================================ COVER
story.append(Spacer(1, 55*mm))
P('NUS Telco Customer Churn', 'title')
story.append(Spacer(1, 6))
P('The whole project explained in plain language', 'subtitle')
story.append(Spacer(1, 4))
P('Orange workflow (O1–O6) · Colab notebook (C1–C4) · results · FAQs', 'subtitle')
story.append(Spacer(1, 22*mm))
cover = Table([[Paragraph('<b>What is inside</b><br/>Every idea, method and number in the project, written so anyone can '
                          'follow it, with 4–5 tough questions (and answers) after each part, the kind a faculty member '
                          'or a sharp classmate might ask.', S['box'])]], colWidths=[130*mm])
cover.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), LIGHT), ('LEFTPADDING', (0, 0), (-1, -1), 12),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 12), ('TOPPADDING', (0, 0), (-1, -1), 10),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 10), ('LINEBEFORE', (0, 0), (0, -1), 4, BLUE)]))
cover.hAlign = 'CENTER'
story.append(cover)
story.append(Spacer(1, 30*mm))
P('Data: 7,043 telecom customers · 26.5% left (churned)<br/>Final model: Logistic Regression · test AUC 0.847', 'subtitle')

from reportlab.platypus.doctemplate import NextPageTemplate
story.append(NextPageTemplate('main')); story.append(PageBreak())

# ================================================================ TOC
P('Contents', 'h2')
toc = TableOfContents(); toc.levelStyles = [S['toc1']]; toc.dotsMinLevel = 0
story.append(toc)
story.append(PageBreak())

# ================================================================ 1
H1(1, 'How to read this guide')
P('This guide walks through the project in the same order we built it. Each part answers three questions: '
  '<b>why</b> we did it, <b>how</b> we did it, and <b>what we found</b>. After each part there is an orange '
  '<b>FAQ</b> box with questions you may be asked in the presentation, and short answers you can give.')
bullets(['<b>Green boxes</b> hold the key takeaway of a section.',
         '<b>Red boxes</b> flag a limitation or a point to be careful about.',
         '<b>Orange boxes</b> are the FAQs.',
         'Section 17 is a one-page summary, and the appendix is a glossary of every technical word used.'])
P('All numbers come from the project files: the Orange workflow <i>churn_final.ows</i>, the Colab notebook '
  '<i>churn_colab.ipynb</i>, and the log <i>churn_log.xlsx</i>.')

# ================================================================ 2
H1(2, 'The big picture: problem, data and plan')
H2('The business problem')
P('A telecom company loses customers every month. This is called <b>churn</b>. Winning a new customer usually costs '
  'more than keeping an existing one, so the company wants to know three things: <b>who</b> is likely to leave, '
  '<b>why</b>, and <b>whether it is worth paying</b> to try to keep them.')
H2('The data')
P('One table (<i>churn.csv</i>) with <b>7,043 customers</b> and <b>21 columns</b>. Each row is one customer at one '
  'point in time. The columns describe:')
bullets(['<b>The person:</b> gender, SeniorCitizen, Partner, Dependents.',
         '<b>The account:</b> tenure (months as a customer), Contract, PaperlessBilling, PaymentMethod, '
         'MonthlyCharges, TotalCharges.',
         '<b>The services:</b> PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, '
         'DeviceProtection, TechSupport, StreamingTV, StreamingMovies.',
         '<b>The answer we want to predict:</b> Churn (Yes / No). <b>1,869 customers (26.5%) left.</b>',
         'customerID is just a label and carries no information.'])
H2('The plan')
table([['Part', 'Tool', 'What it does'],
       ['O1', 'Orange', 'Load the data and tell Orange what each column is'],
       ['O2', 'Orange', 'Explore: which customers leave, and what they have in common'],
       ['O3', 'Orange', 'Split customers into training, validation and test groups'],
       ['O4', 'Orange', 'Prepare the data, train 5 models, tune them on validation'],
       ['O5', 'Orange', 'Score the models once on the untouched test group; pick the final model'],
       ['O6', 'Orange', 'Group the customers who left into 3 segments for marketing'],
       ['C1', 'Colab', 'Check how much data preparation and tuning each add'],
       ['C2', 'Colab', 'Which customers are worth a retention offer? Profit by cutoff'],
       ['C3', 'Colab', 'Is the model fair to seniors, families and genders?'],
       ['C4', 'Colab', 'How to prove an offer works: a simulated trial']],
      [16, 20, 138])
faq([
    ('Why is churn a machine-learning problem at all? Couldn\'t you just look at the data?',
     'Looking at the data (O2) tells us which <i>groups</i> leave more, for example month-to-month customers. But '
     'a real customer belongs to many groups at once. A model combines all 18 facts about a customer into one risk '
     'score, so we can rank individual customers from most to least likely to leave.'),
    ('Is 7,043 customers enough?',
     'Yes, for these methods. Even after splitting, the model learns from 4,226 customers, which includes about '
     '1,120 who left. The results were stable when we re-split the data 10 different ways (C1), which is a good sign '
     'that we have enough.'),
    ('Is the data real, and does it represent the company today?',
     'It is a single snapshot: each customer appears once, with no history over time. That is the main limitation. '
     'We can see <i>who</i> left, but not the sequence of events before they left, so we describe patterns, not '
     'causes. A live system would need to be retrained on recent data.'),
    ('Why use both Orange and Colab?',
     'Orange is visual, so every step can be shown and checked on a canvas. Colab (Python) is used for things Orange '
     'cannot easily do: profit calculations, fairness statistics and trial simulations. Colab reads the predictions '
     'exported from Orange, so both tools report the same numbers.'),
])

# ================================================================ 3
H1(3, 'Key ideas in plain words')
P('A few ideas come up again and again. Understanding these makes every later section easy.')
H2('Learning from examples (supervised learning)')
P('We show the computer thousands of past customers together with the answer (left or stayed). It looks for patterns '
  'that link the facts to the answer, then uses those patterns to predict the answer for customers it has not seen. '
  'The facts are called <b>features</b> and the answer is called the <b>target</b>.')
H2('Training, validation and test groups')
P('Think of a student preparing for an exam. The <b>training</b> group is the textbook the student learns from. '
  'The <b>validation</b> group is the practice exam used to decide how to study (which model and which settings). '
  'The <b>test</b> group is the final exam, taken once, at the end. If the student saw the final exam while '
  'studying, the grade would be meaningless. That mistake is called <b>data leakage</b>.')
H2('Overfitting')
P('A model that memorises the textbook, including its typos, does brilliantly on the textbook and badly on new '
  'questions. That is <b>overfitting</b>. We spot it when the training score is much higher than the validation score.')
H2('Probability, cutoff and the confusion matrix')
P('Our model gives every customer a <b>probability of leaving</b>, from 0 to 1. To act on it we choose a '
  '<b>cutoff</b>: everyone above it is flagged as "will leave". Comparing the flags with what really happened '
  'gives four outcomes:')
table([['', 'Model says: will stay', 'Model says: will leave'],
       ['Really stayed', 'Correct (true negative)', '<b>False alarm</b> (false positive): a loyal customer wrongly flagged'],
       ['Really left', '<b>Missed leaver</b> (false negative)', 'Correct catch (true positive)']], [32, 60, 82])
bullets(['<b>Precision:</b> of the customers we flagged, how many really left? ("When we raise the alarm, how often are we right?")',
         '<b>Recall</b> (also called the catch rate): of the customers who really left, how many did we flag?',
         '<b>False-alarm rate:</b> of the loyal customers, how many did we wrongly flag?'])
H2('AUC: the main score we use')
P('<b>AUC</b> answers one simple question: <i>pick one customer who left and one who stayed at random. How often does '
  'the model give the leaver the higher risk score?</i> 0.5 means coin-flipping, 1.0 means perfect. Our final model '
  'scores <b>0.847</b>: it ranks the leaver above the stayer about 85% of the time. AUC does not depend on the '
  'cutoff, which is why we use it to compare models.')
box('Key takeaway.', 'The model\'s job is to <b>rank</b> customers by risk (measured by AUC). Choosing where to draw '
    'the line, the cutoff, is a separate <b>business</b> decision (Section 13).')
faq([
    ('Why not just use accuracy? It is easier to explain.',
     'Because 73.4% of test customers stayed. A "model" that simply says "nobody will leave" is 73.4% accurate and '
     'completely useless. Accuracy rewards ignoring the minority we care about. AUC is not fooled by this imbalance.'),
    ('The classes are imbalanced (26.5% vs 73.5%). Did you oversample or rebalance them?',
     'No. 26.5% is only a mild imbalance, and we deal with it in two other ways: we judge models by AUC, which '
     'ignores the imbalance, and we choose the cutoff by profit (C2) rather than by the default 0.5. Rebalancing '
     'would distort the probabilities that the profit calculation relies on.'),
    ('Is an AUC of 0.847 good?',
     'It is solid for churn prediction from a single snapshot. A score near 0.85 means the model separates leavers '
     'from stayers well, but it is far from perfect: some customers leave for reasons the data does not capture '
     '(moving house, a competitor\'s offer, a bad service call).'),
    ('What exactly is data leakage, and how do you know you avoided it?',
     'Leakage is when information from the test group sneaks into training. We avoided it in three ways: the test '
     'group was split off before any modelling; all preparation (scaling, encoding) was learned from the training '
     'group only; and the test group was scored exactly once, after every decision had been made on validation.'),
    ('Why do you call it "probability" if the model can be wrong?',
     'A probability of 0.7 means "of 10 customers who look like this, about 7 leave". It is a statement about '
     'groups of similar customers, not a promise about one person.'),
])

# ================================================================ 4
H1(4, 'O1 · Loading the data and setting column roles')
P('<b>Why:</b> before a model can learn, Orange must know which column is the answer, which columns are facts, '
  'and which to ignore.')
P('<b>How:</b> in the File widget we set:')
bullets(['<b>Churn = target</b>: the answer to predict.',
         '<b>customerID = meta</b>: kept for reference, never used for learning (it is just a name tag).',
         '<b>TotalCharges = skip</b>: see below.',
         '<b>SeniorCitizen = categorical</b>: it is stored as 0/1, but it is a yes/no label, not an amount.',
         'A Data Table confirmed all <b>7,043 rows</b> loaded, with <b>18 features</b> used for learning.'])
H2('Why we skipped TotalCharges')
bullets(['It is stored as <b>text</b>, not as a number, and <b>11 customers have it blank</b> (all brand-new, tenure 0).',
         'It is almost exactly <b>tenure × MonthlyCharges</b> (the match is 0.9996 out of 1). It repeats information the '
         'model already has, so it adds nothing new.',
         'Colab C1 confirmed that dropping it costs nothing: AUC 0.761 with it, 0.759 without, a difference smaller '
         'than normal random variation.'])
faq([
    ('Throwing away a column sounds risky. How do you know nothing was lost?',
     'Two checks. First, TotalCharges is almost perfectly explained by two columns we keep (r = 0.9996). Second, '
     'we measured it in C1: the score did not drop beyond normal variation.'),
    ('Why treat SeniorCitizen as categorical when it is already a number?',
     'Because "1" means "is a senior", not "one unit of seniority". Treating it as a category stops the model from '
     'doing arithmetic on a label.'),
    ('Why not drop customerID completely?',
     'It is kept as a "meta" column so we can trace any prediction back to the actual customer, which marketing '
     'needs to send offers. It is never used to learn.'),
    ('There were 11 blank values. Why not fill them in?',
     'Because we skipped the whole column, the blanks never reach the model. If we had kept it, the right fill would '
     'be 0, since all 11 are customers in their first month who have not been charged yet.'),
])

# ================================================================ 5
H1(5, 'O2 · Exploring the data: who leaves?')
P('<b>Why:</b> before modelling, we look at the data to understand which customers leave. This builds intuition, '
  'checks that the data makes sense, and gives marketing findings they can use straight away.')
P('<b>How:</b> separate Distribution charts for Contract, InternetService and tenure, each split by Churn; a Rank '
  'widget that scores each column by how much it tells us about churn; and a "churners only" view to see how the '
  'monthly bill combines with other factors.')
H2('Finding 1: contract type is the strongest signal')
table([['Contract', 'Churn rate'], ['Month-to-month', '<b>42.7%</b>'], ['One year', '11.3%'], ['Two year', '2.8%']],
      [60, 40])
fig(os.path.join(HERE, 'fig_contract.png'), 'Orange Distributions: share of customers who stayed (blue) and left (red) '
    'by contract type. Month-to-month customers leave far more often.', 105)
H2('Finding 2: fiber customers leave most')
P('Fiber optic 41.9%, DSL 19.0%, no internet 7.4%. Fiber is the premium (most expensive) product, so price and '
  'expectations probably play a part.')
H2('Finding 3: the first year is the danger zone')
P('Customers who left had been with the company <b>18.0 months</b> on average, against <b>37.6 months</b> for those '
  'who stayed. In the first 12 months, <b>47.4%</b> leave; after 4 years, only 9.5%.')
fig(os.path.join(HERE, 'fig_tenure.png'), 'Orange Distributions: chance of leaving (red) falls steadily the longer '
    'someone has been a customer (tenure, in months).', 115)
P('Two reasons explain this, and both matter for the presentation:')
bullets(['<b>Survivorship:</b> customers who were a poor fit find out early and leave early. The ones still here after '
         '4 years are mostly the happy ones. <i>Long tenure does not make people loyal; loyal people end up with long '
         'tenure.</i> Even among month-to-month customers only, churn falls from 55% (0–6 months) to 26% (49–72 months).',
         '<b>Switching costs build up:</b> long-standing customers have more add-ons (47% have OnlineSecurity vs 10% of '
         'new customers) and more pay automatically (67% vs 17%). Each extra service, and a bill that pays itself, '
         'makes leaving more hassle.'])
H2('Finding 4: the monthly bill matters in combination, not alone')
bullets(['On its own, MonthlyCharges ranks low (0.020) because it mostly reflects the product: phone-only about $21, '
         'DSL about $58, fiber about $92.',
         'Among the 1,869 customers who left, <b>68.2% paid $70 or more</b>.',
         '<b>Fiber + month-to-month = 62.2% of all leavers.</b>',
         'For customers with the same tenure, a higher bill does mean more churn: new customers (0–12 months) paying '
         '$90+ leave at <b>76%</b>, against 22% for those paying under $30.',
         'Leavers are 26.5% of customers but <b>30.5% of monthly revenue</b> (about $139k a month).'])
H2('Finding 5: what Rank says')
P('Top 5 columns by information about churn: Contract 0.099, OnlineSecurity 0.062, TechSupport 0.061, '
  'InternetService 0.052, tenure 0.047. Rank was used only to <i>describe</i> the data, not to choose columns for '
  'the model, because Rank looked at all customers including the future test group.')
box('Key takeaway.', 'The highest-risk customer is <b>new, on a month-to-month contract, on fiber, with a bill of $70 '
    'or more</b>. Contract and the first year matter most.')
box('Be careful.', 'These are patterns, not proof of cause. We cannot say "fiber causes churn". Fiber customers may '
    'differ in other ways (for example more competitor offers in their area).', WARNBG, WARNLINE)
faq([
    ('Contract-lapse is a nice story. Can you actually see contracts expiring in the data?',
     'No. The data has no contract history, so we cannot see a contract ending. What we can show is that among '
     'long-standing customers, those currently on month-to-month churn far more (29.6%) than one-year (13.0%) or '
     'two-year (3.2%) customers. "Contracts lapse and nobody renews them" is a <i>hypothesis</i> consistent with that, '
     'not a proven fact.'),
    ('If fiber customers leave so much, should the company stop selling fiber?',
     'No. Fiber is also the highest-revenue product. The finding says fiber customers on month-to-month contracts in '
     'their first year are fragile, so the fix is onboarding, contract incentives and bundled support, not dropping '
     'the product.'),
    ('Why did you not use Rank to pick the best columns for the model?',
     'Rank was computed on all 7,043 customers, including the test group. Choosing columns with it would let test '
     'information leak into model design. We kept every column and let each model weigh them itself.'),
    ('MonthlyCharges ranks low, but you say the bill matters. Isn\'t that a contradiction?',
     'No. Rank scores each column alone. On its own, the bill mostly tells you which product someone has. Combined '
     'with tenure and contract, it becomes informative: a high bill hurts most for new, uncommitted customers.'),
    ('Is "survivorship" just a guess?',
     'It is an explanation that fits the evidence: churn falls with tenure even within the same contract type. '
     'Proving it would need data that follows each customer over time, which we do not have.'),
])

# ================================================================ 6
H1(6, 'The fairness flag: personal columns')
P('<b>Why:</b> four columns describe the <b>person</b>, not the service they bought. If the model leans on them, its '
  'mistakes may fall more on some groups of people. Fairness is one of the Responsible AI principles from the course.')
table([['Column', 'Churn (group vs other)', 'Why it matters'],
       ['SeniorCitizen', '41.7% vs 23.6%', 'Age is a protected trait. The main check.'],
       ['Dependents', 'none 31.3% vs has 15.5%', 'Family status, and a <b>stand-in for age</b>: only 8% of seniors have dependents vs 34% of others'],
       ['Partner', 'none 33.0% vs has 19.7%', 'Family status; moderate gap'],
       ['gender', '26.9% vs 26.2%', 'Protected trait, but no real gap']], [32, 45, 97])
P('<b>Decision:</b> we kept all four columns in the model and measured the effect on each group (Section 14). '
  'Removing SeniorCitizen alone would not remove age from the model, because Dependents carries much of the same '
  'information. This is the "proxy" problem.')
faq([
    ('Isn\'t it discriminatory to use age in the model at all?',
     'That is a fair concern. Removing the column does not remove the effect, because other columns act as proxies '
     '(Dependents, and even product choices). We chose transparency: keep the columns, measure the impact on each '
     'group (C3), and make the action harmless for anyone wrongly flagged.'),
    ('What is a proxy, in simple terms?',
     'A column that indirectly reveals another one. If almost no seniors have dependents, then "no dependents" '
     'partly means "older". A model can learn age through it even if the age column is deleted.'),
    ('Why check gender if there is no gap?',
     'Because a fairness check is only convincing if it covers every protected trait. Showing that gender is fine is '
     'a result in itself.'),
    ('Would dropping all four personal columns make the model fair?',
     'Not necessarily. Seniors genuinely leave more often, and that pattern also shows up in the services they use. '
     'The model would still flag them more, and we would lose the ability to measure it.'),
])

# ================================================================ 7
H1(7, 'O3 · Splitting the customers: 60 / 20 / 20')
P('<b>Why:</b> to judge a model honestly, it must be tested on customers it never saw. We also need a separate group '
  'for making decisions (which model, which settings) so that the final test stays untouched.')
P('<b>How:</b> two Data Sampler widgets. The first takes 60% for training. The second splits the remaining 40% in '
  'half: 20% validation and 20% test. Both are <b>stratified</b> and use a <b>fixed seed (42)</b>.')
table([['Group', 'Customers', 'Churn rate', 'Used for'],
       ['Training', '4,226', '26.53%', 'Learning patterns'],
       ['Validation', '1,409', '26.54%', 'Comparing models and choosing settings'],
       ['Test', '1,408', '26.56%', 'One final, honest score']], [35, 30, 30, 79])
bullets(['<b>Stratified</b> means each group keeps the same share of leavers (about 26.5%), so no group is '
         'accidentally easier or harder.',
         '<b>Fixed seed</b> means the random split is repeatable: anyone re-running the workflow gets the same groups.'])
faq([
    ('Why 60/20/20 and not the common 80/20?',
     'An 80/20 split has no separate validation group, so model choices would be made on the test group, which '
     'would then no longer be an honest final exam. 60/20/20 gives one group for decisions and one for the final check.'),
    ('Why not cross-validation instead?',
     'Cross-validation is a good alternative. We chose a fixed validation group because it keeps the Orange workflow '
     'simple to follow and makes the "test once" rule easy to show. In C1 we did repeat the analysis over 10 random '
     'splits to make sure results were not luck.'),
    ('Why seed 42? Did you try seeds until the results looked good?',
     'No. 42 is a conventional choice made before modelling. Its only job is repeatability. The C1 check over 10 '
     'different splits shows our conclusions do not depend on one lucky split.'),
    ('What would happen without stratification?',
     'With random luck, the test group might get, say, 24% leavers and the training group 28%. Scores would then '
     'partly reflect the split rather than the model.'),
])

# ================================================================ 8
H1(8, 'O4 · Preparing the data and training five models')
H2('Preparing the data')
bullets(['<b>One-hot encoding:</b> each category gets its own yes/no column. Contract becomes three columns '
         '(month-to-month yes/no, one-year yes/no, two-year yes/no). If we numbered them 0/1/2, the model would think '
         '"two-year" is twice "one-year", which is meaningless. 18 features become 45 columns.',
         '<b>Normalising:</b> putting every number on a similar scale. Otherwise tenure (0–72) and MonthlyCharges '
         '(18–119) would dominate the yes/no columns for models that measure distance.',
         'This preparation is <b>learned from the training group only</b> and then applied to the others, so no '
         'information leaks.',
         'The Tree does not need it (trees split on categories directly), so it gets the raw features.'])
H2('The five models, in plain words')
table([['Model', 'How it thinks', 'Final settings'],
       ['Logistic Regression', 'Gives each fact a weight (plus or minus), adds them up and turns the total into a probability. '
        'Simple, fast and easy to explain.', 'L2 regularisation, C = 0.01 (strong restraint)'],
       ['Decision Tree', 'A flowchart of yes/no questions ("month-to-month? fiber? tenure under 12?") ending in a churn rate.',
        'Max depth 7, at least 50 customers per leaf'],
       ['kNN', 'Finds the k most similar past customers and uses how many of them left.', 'k = 50, Manhattan distance'],
       ['SVM', 'Draws the best dividing line (boundary) between leavers and stayers.', 'Linear, C = 0.1, no iteration limit'],
       ['Neural Network', 'Layers of small calculators ("neurons") that learn combinations of facts.',
        '1 hidden layer of 16 neurons, ReLU, Adam, alpha = 1']], [32, 92, 50])
H2('Tuning: finding the best settings')
P('Each model has settings ("knobs"), for example the number of neighbours in kNN. We tried <b>46 combinations</b> '
  '(all recorded in the Excel log) and kept the one with the best <b>validation</b> AUC. The test group was not used.')
table([['Model', 'Validation AUC (best setting)'],
       ['Logistic Regression', '<b>0.852</b>'], ['Neural Network', '0.848'], ['SVM', '0.840'],
       ['Decision Tree', '0.837'], ['kNN', '0.836']], [60, 60], hl=[1])
box('Key takeaway.', 'All five models land close together (0.836–0.852). The data, not the algorithm, sets the limit. '
    'Logistic Regression was best on validation, so it was chosen before looking at the test group.')
faq([
    ('Why only these five models? Why not Random Forest or Gradient Boosting?',
     'We stayed within the methods taught in the course. Ensemble methods might add a little, but our five models '
     'all scored within 0.016 of each other, which suggests the limit is the information in the data. Simple, '
     'explainable models are also easier for marketing to trust.'),
    ('What does "regularisation" mean, and why C = 0.01?',
     'It is a restraint that stops the model from relying too heavily on any single fact, which reduces overfitting. '
     'C = 0.01 is a strong restraint; it gave the best validation score, meaning a cautious model generalises best here.'),
    ('kNN with k = 50 sounds like a lot of neighbours. Why?',
     'With few neighbours (k = 5), predictions are noisy because a handful of unusual customers can swing them. '
     'Averaging over 50 similar customers gives a steadier estimate. Validation AUC improved up to about k = 50 and '
     'then levelled off.'),
    ('Why was the SVM\'s iteration limit removed?',
     'With the default limit, the SVM stopped before it had finished learning and gave a very poor score. Removing '
     'the limit lets it finish properly.'),
    ('Did you tune on the test group even a little?',
     'No. Every one of the 46 tuning runs was scored on validation. The test group was used once, in O5.'),
])

# ================================================================ 9
H1(9, 'Inside the Neural Network')
P('Because neural networks often attract questions, here is what ours actually looks like.')
bullets(['<b>Structure:</b> 45 inputs, then <b>one hidden layer of 16 neurons</b>, then 1 output (the probability).',
         '<b>Parameters:</b> 753 numbers to learn (45 × 16 + 16 for the hidden layer, plus 16 + 1 for the output).',
         '<b>Training:</b> up to 500 passes ("epochs") over the data were allowed. It stopped on its own after '
         '<b>196</b>, once it stopped improving.',
         '<b>alpha = 1</b> is a strong restraint against overfitting (the same idea as regularisation above).'])
H2('What happens if we add more layers?')
table([['Network', 'Restraint (alpha)', 'Training AUC', 'Validation AUC', 'Verdict'],
       ['16', '1 (strong)', '0.866', '<b>0.846</b>', 'Best balance'],
       ['16-16', '1 (strong)', '0.872', '0.842', 'No gain'],
       ['16-16', '0.0001 (weak)', '0.916', '0.810', 'Overfitting'],
       ['16-16-16', '0.0001 (weak)', '0.935', '0.801', 'Overfitting'],
       ['64-64-64', '0.0001 (weak)', '0.995', '0.767', 'Memorising']], [30, 34, 30, 32, 48], hl=[1])
P('Bigger networks score almost perfectly on the customers they learned from and worse on new ones: they memorise '
  'instead of learning. For a table of 18 facts, a small network is enough.')
faq([
    ('Isn\'t a neural network always better than logistic regression?',
     'No. Neural networks shine with huge amounts of complex data such as images or text. For a small table of '
     '18 facts, a simple model captures almost all the signal. Ours confirms it: the networks gain nothing over '
     'logistic regression on validation.'),
    ('What is an epoch?',
     'One full pass through all training customers. The network adjusts its 753 numbers a little after each batch '
     'of customers; after 196 passes the improvement stopped, so training ended.'),
    ('What do ReLU and Adam mean?',
     'ReLU is the rule each neuron uses: pass the signal on if it is positive, otherwise output zero. Adam is the '
     'method for adjusting the numbers step by step; it adapts the step size automatically.'),
    ('How do you know the deep network is overfitting and not just better?',
     'Its training score rises (to 0.995) while its validation score falls (to 0.767). Better learning would raise both.'),
])

# ================================================================ 10
H1(10, 'O5 · The final exam: scoring on the test group')
P('<b>Why:</b> after every choice was made on validation, we score all five tuned models <b>once</b> on the 1,408 '
  'test customers. This is the honest estimate of how the model will perform on new customers.')
table([['Model', 'Validation AUC', 'Test AUC'],
       ['<b>Logistic Regression (chosen)</b>', '<b>0.852</b>', '0.8468'], ['Neural Network', '0.848', '<b>0.8473</b>'],
       ['SVM', '0.840', '0.8385'], ['kNN', '0.836', '0.8304'], ['Decision Tree', '0.837', '0.8273']], [70, 45, 45], hl=[1])
H2('The confusion matrix (Logistic Regression, cutoff 0.50)')
table([['', 'Predicted: stay', 'Predicted: leave', 'Total'],
       ['Really stayed', '950', '84 (false alarms)', '1,034'],
       ['Really left', '186 (missed)', '188 (caught)', '374'],
       ['Total', '1,136', '272', '1,408']], [40, 45, 45, 30])
bullets(['<b>Accuracy</b> 80.8% (against 73.4% for "nobody leaves").',
         '<b>Precision</b> 69.1%: when it flags someone, it is right about 7 times in 10.',
         '<b>Recall</b> 50.3%: it catches about half of the leavers at the default cutoff. Lowering the cutoff catches '
         'more, at the cost of more false alarms. Section 13 finds the best balance in money terms.'])
fig(os.path.join(HERE, 'fig_roc.png'), 'ROC curves of all five models on the test group. The closer a curve hugs the '
    'top-left corner, the better. The curves almost overlap: the models perform very similarly.', 105)
faq([
    ('The Neural Network scored higher on test. Why didn\'t you pick it?',
     'Because the choice was made on validation, where Logistic Regression won. Switching after seeing the test '
     'score would turn the test into another validation round. The gap (0.0005) is also far smaller than normal '
     'random variation, and logistic regression is easier to explain.'),
    ('Recall is only 50%. Isn\'t the model missing half the leavers?',
     'At the default 0.50 cutoff, yes. But the cutoff is adjustable. Lowering it catches more leavers and sends more '
     'offers to loyal customers. C2 chooses the cutoff that makes the most money rather than accepting 0.50.'),
    ('What is the ROC curve showing?',
     'For every possible cutoff, it plots the share of leavers caught (up) against the share of loyal customers '
     'wrongly flagged (across). AUC is the area under this curve.'),
    ('Will the model keep scoring 0.847 in real life?',
     'Only if future customers behave like these. Prices, competitors and products change, so the model should be '
     'checked regularly and retrained on recent data.'),
])

# ================================================================ 11
H1(11, 'O6 · Three segments of customers who left')
P('<b>Why:</b> marketing cannot design 1,869 individual offers. Grouping the leavers into a few clear types lets '
  'them design one offer per type.')
P('<b>How:</b> k-Means clustering on the 1,869 leavers only, using tenure and MonthlyCharges (normalised). k-Means '
  'places k centre points and assigns every customer to the nearest one, repeating until the groups settle. '
  'We tried k = 2 to 8 and measured how well separated the groups are (the <b>silhouette</b> score): k = 3 was best (0.513).')
fig(os.path.join(HERE, 'fig_segments.png'), 'Each dot is a customer who left, placed by tenure (across) and monthly '
    'bill (up). Colours show the three segments found by k-Means.', 110)
table([['Segment', 'Leavers', 'Profile', 'Share of lost revenue', 'Suggested offer'],
       ['C1 New fiber, no contract', '950 (51%)', 'Median 7 months, $83.8, 96% fiber, 98% month-to-month', '<b>57%</b>',
        'First-90-days onboarding, 1-year contract discount, free security/support trial, autopay'],
       ['C2 Loyal premium', '454 (24%)', 'Avg 47.6 months, $91.9, 86% fiber, many streamers', '30%',
        'Loyalty rewards, price review at renewal, proactive check-in'],
       ['C3 New budget', '465 (25%)', 'Median 3 months, $38.3, DSL or phone only', '13%',
        'Low-cost automated welcome, cheap starter bundle']], [30, 20, 48, 22, 54], hl=[1])
box('Key takeaway.', 'Segment C1 is half of all leavers and more than half the lost revenue. That is where the '
    'retention budget should go first.')
faq([
    ('Why cluster only the customers who left?',
     'Because the goal is to design offers for leavers. Clustering everyone would mostly describe loyal customers, '
     'who are three quarters of the data.'),
    ('Why only two columns (tenure and bill)? Isn\'t that too simple?',
     'Two columns give segments marketing can understand and act on, and they can be drawn on one chart. After '
     'clustering we described each segment with all the other columns (contract, fiber and so on).'),
    ('Why k = 3? Couldn\'t you pick any number?',
     'We compared k = 2 to 8 with the silhouette score, which measures how clearly separated the groups are. k = 3 '
     'scored highest (0.513), and three segments are also a practical number for campaigns.'),
    ('Why normalise before clustering?',
     'k-Means measures distance. Without normalising, the bill (in dollars, up to 119) and tenure (in months, up to '
     '72) would be weighted by their units rather than their importance.'),
    ('Is k-Means the same as the prediction models?',
     'No. The prediction models learn from known answers (left or stayed). k-Means has no answer to learn from; it '
     'simply finds natural groups. That is called unsupervised learning.'),
])

# ================================================================ 12
H1(12, 'C1 · Does data preparation or tuning matter more?')
P('<b>Why:</b> the Orange workflow made three preparation choices (skip TotalCharges, keep every service column, '
  'one-hot encode) and tuned every model. C1 measures how much each choice is worth, using a simple kNN model.')
P('<b>How:</b> start from the simplest preparation (every text column turned into a number code), add Orange\'s '
  'choices one at a time, then tune k. Each version is scored by AUC, averaged over <b>10 random splits</b> so one '
  'lucky split cannot decide the result.')
table([['Step', 'Input columns', 'AUC (average of 10 splits)'],
       ['Simplest: number codes for every text column', '19', '0.761'],
       ['+ skip TotalCharges', '18', '0.759'], ['+ one-hot encoding', '44', '0.764'],
       ['Check: same, but InternetService removed', '41', '0.760'],
       ['One-hot while TotalCharges is still text', '6,575', '0.604'],
       ['Tuned: k = 50 neighbours instead of 5', '44', '<b>0.822</b>']], [95, 30, 49], hl=[6])
fig(os.path.join(SHOTS, 'C1_prep_tuning_auc.png'), 'Left: preparation steps change the score only slightly. '
    'Right: tuning the number of neighbours (k) gives the big gain, levelling off after about 50.', 165)
box('Key takeaway.', 'Preparation makes the model <b>trustworthy</b> (inputs mean what they say); tuning makes it '
    '<b>good</b>. Tuning added about 10 times more than any single preparation step.')
faq([
    ('If preparation barely changes the score, why bother?',
     'Because a model built on meaningless inputs can look fine by luck and fail later. One-hot encoding stops the '
     'model from treating "two-year contract" as twice "one-year". And getting the order wrong is costly: encoding '
     'TotalCharges as text created 6,575 columns and dropped AUC to 0.604.'),
    ('Why use kNN in C1 instead of the final Logistic Regression?',
     'kNN is the model most sensitive to preparation (it measures distances between customers), so it shows the '
     'effect of each step most clearly. It is a test tool here, not the final model.'),
    ('What does "average of 10 splits" protect against?',
     'One random split can be lucky or unlucky. The scores moved by about ±0.012 between splits, so any difference '
     'smaller than that is noise. That is why we call 0.761 vs 0.759 "no change".'),
    ('Does 0.822 here match Orange?',
     'Yes, closely. Orange\'s tuned kNN (also k = 50) scored 0.836 on validation and 0.830 on test. Small '
     'differences come from different splits and settings.'),
])

# ================================================================ 13
H1(13, 'C2 · Which customers are worth a retention offer?')
P('<b>Why:</b> Orange flags a customer as a leaver when the risk is 50% or more. That is a statistics habit, not a '
  'business rule. Every offer costs money, but only leavers who actually stay bring money back. The best '
  '<b>cutoff</b> is the one that makes the most profit.')
H2('How profit is calculated')
P('<b>Profit = money kept from leavers who stay − cost of all offers sent.</b> Money kept = success rate × monthly '
  'bill × profit margin × 12 months, for each real leaver who got the offer. Every offer costs $50, including those '
  'sent to loyal customers who were never going to leave.')
P('<b>Starting assumptions</b> (placeholders, not measured): profit margin 30% of the bill, customers kept for 12 '
  'months, $50 offer, offer works 30% of the time.')
table([['Strategy', 'Offers', 'Real leavers reached', 'Wasted on loyal', 'Profit', 'Break-even'],
       ['Offer to everyone', '1,408', '374', '1,034', '<b>−$40,756</b>', '71.2%'],
       ['Risk ≥ 0.50 (Orange default)', '272', '188', '84', '$2,991', '24.6%'],
       ['<b>Risk ≥ 0.57 (best)</b>', '205', '151', '54', '<b>$3,397</b>', '<b>22.5%</b>']],
      [45, 20, 30, 27, 26, 26], hl=[3])
fig(os.path.join(SHOTS, 'C2_profit_cutoff.png'), 'Left: profit at every cutoff, a hill with its top at 0.57. '
    'Right: how often the offer must work just to break even; it falls as we target fewer, higher-risk customers.', 170)
H2('The break-even rate, step by step (cutoff 0.57)')
bullets(['Offers cost 205 × $50 = <b>$10,250</b>.',
         'The 151 real leavers pay $83.69 a month on average. At a 30% margin over 12 months, each one kept is worth '
         'about <b>$301</b>. If all 151 stayed: $45,491.',
         '$10,250 ÷ $45,491 = <b>22.5%</b>. The offer must keep about 34 of the 151 leavers (1 in 4.5) just to pay for '
         'itself.'])
H2('What if the assumptions change? (sensitivity tables)')
P('The notebook repeats the calculation for margins of 30/50/100%, success rates of 10–40% and offer costs of '
  '$25/$50/$100. Three lessons:')
bullets(['<b>Some campaigns should not run:</b> a $100 offer at a 30% margin loses money unless it works 40% of the time.',
         '<b>Cheap, effective offers mean targeting more people:</b> the best cutoff falls as low as 0.07.',
         '<b>Expensive, weak offers mean targeting only the riskiest:</b> the cutoff rises to about 0.78.'])
box('Key takeaway.', 'The model ranks customers; the <b>cutoff is a business decision</b> set by margin, offer cost and '
    'success rate. With the placeholder numbers, offer only to customers with a risk of 0.57 or more.')
box('Be careful.', 'The 30% success rate, 30% margin and $50 cost are <b>placeholders</b>: neither the data nor the '
    'brief gives them. The break-even rate (22.5%) does not depend on the success rate, so it is the most reliable '
    'number here. The real success rate must come from a trial (Section 15).', WARNBG, WARNLINE)
faq([
    ('Where does the 30% success rate come from?',
     'It is a placeholder. The data contains no offers, and neither the brief nor the course gives a figure. That is '
     'why we show the sensitivity tables (10% to 40%) and lead with the break-even rate, which does not use it.'),
    ('Why 12 months? Customers might stay much longer once saved.',
     'Twelve months is a deliberately cautious horizon. A longer one would make each saved customer more valuable, '
     'lower the best cutoff and raise profit, so our numbers are on the safe side.'),
    ('Why is profit based on margin and not on the full bill?',
     'Because the company keeps only its profit margin, not the whole bill: the rest pays for the network and '
     'staff. Using the full bill would overstate what a saved customer is worth.'),
    ('$3,397 sounds small for a company. Is this worth doing?',
     'That figure is for the 1,408 test customers only, about 20% of the base, so roughly $17k for everyone, per '
     'campaign, under cautious assumptions. The bigger lesson is avoiding the alternative: offering to everyone loses '
     'about $41k on the same customers.'),
    ('Why not just use 0.50, since it is close to 0.57 anyway?',
     '0.57 earns 14% more with 25% fewer offers. More importantly, under other assumptions the best cutoff ranges '
     'from 0.07 to 0.78, so 0.50 is only near the best by coincidence.'),
])

# ================================================================ 14
H1(14, 'C3 · Is the model fair?')
P('<b>Why:</b> a model can be accurate overall and still make most of its mistakes on one group. A <b>false alarm</b> '
  'means a loyal customer is treated as a leaver: they may get unwanted calls or pressure.')
P('<b>How:</b> on the 1,408 test customers, at the 0.50 and 0.57 cutoffs, we compared for each group the false-alarm '
  'rate (with a 95% range), the catch rate and precision. A false-alarm ratio above 1.25 between two groups is flagged.')
table([['Group (cutoff 0.57)', 'Loyal customers wrongly flagged', 'Ratio', 'Precision', 'Verdict'],
       ['Seniors vs others', '18.1% vs 3.4%', '5.3×', '72.6% vs 74.4%', '<b>FLAG</b>'],
       ['No dependents vs has', '7.9% vs 0.5%', '15.8×', '73.1% vs 83.3%', '<b>FLAG</b>'],
       ['No partner vs has', '8.4% vs 2.4%', '3.5×', '73.0% vs 75.5%', '<b>FLAG</b>'],
       ['Female vs male', '5.7% vs 4.7%', '1.2×', '72.5% vs 75.0%', 'ok']], [40, 50, 18, 36, 30])
fig(os.path.join(SHOTS, 'C3_fairness_FPR.png'), 'Share of loyal customers wrongly flagged, by group (cutoff 0.57). '
    'Red bars are the groups that get far more false alarms.', 160)
H2('Why this happens')
P('Seniors genuinely leave more often (43.8% vs 23.3% in the test group), so the model gives them higher risk scores. '
  'When it flags a senior it is right about as often as for anyone (precision 72.6% vs 74.4%). It is <b>equally '
  'trustworthy per flag</b> but <b>more suspicious</b> of seniors, so more loyal seniors get caught up.')
H2('Can we fix it?')
table([['Approach', 'Offers', 'Profit', 'Seniors wrongly flagged', 'Leaving seniors caught'],
       ['One cutoff (0.57) for everyone', '205', '$3,397', '18.1%', '61.6%'],
       ['Stricter cutoff for seniors (0.74)', '145', '$2,653', '3.1%', '20.2%']], [55, 18, 22, 40, 39])
P('A separate senior cutoff evens out false alarms, but it misses most leaving seniors, cuts profit by 22%, and treats '
  'people differently by age, which may itself be unlawful.')
box('Recommendation.', 'Keep one cutoff for everyone, but make the action harmless for anyone wrongly flagged: soft, '
    'opt-in offers (no pressure calls), human review of senior flags, and false-alarm rates tracked by group in every '
    'campaign.')
faq([
    ('If precision is equal for everyone, isn\'t the model already fair?',
     'It depends on the definition. Equal precision means a flag is equally reliable for every group. Equal '
     'false-alarm rates mean loyal customers are equally likely to be bothered. When groups have different churn '
     'rates, you mathematically cannot have both at once, so the business must choose which matters more.'),
    ('There are only 226 seniors in the test group. Is the gap real or luck?',
     'We checked with 95% ranges: seniors 12.4–25.7% vs others 2.4–4.8%. The ranges do not overlap, so the gap is '
     'very unlikely to be chance.'),
    ('Why is 1.25 the threshold for a flag?',
     'It is a common rule of thumb (the inverse of the "four-fifths" rule used in fairness audits). Our flagged gaps '
     'are 3.5× to 16×, far beyond any reasonable threshold, so the conclusion does not depend on the exact value.'),
    ('Why not just remove the senior column and retrain?',
     'Age would still reach the model through proxies such as Dependents, and we would lose the ability to measure '
     'the effect. Measuring and managing the impact is more honest than hiding the column.'),
    ('Is a false alarm really harmful? They just get a discount.',
     'A discount is harmless; pressure calls, account reviews or reduced service are not. That is why the '
     'recommendation is to make the action gentle and opt-in.'),
])

# ================================================================ 15
H1(15, 'C4 · Proving an offer works: the simulated trial')
P('<b>Why:</b> the model predicts <b>who</b> will leave. It cannot tell us whether an offer will <b>stop</b> them. '
  'Some high-risk customers leave whatever we do, and some would have stayed anyway. If we send offers and see that '
  '"60% stayed", we cannot tell how many stayed <i>because of</i> the offer. The only fair test is a '
  '<b>randomised trial</b>: randomly give half the high-risk customers the offer, and compare how many leave in each '
  'group. This is the Orange Belgium-style design in the project brief.')
P('<b>The catch:</b> our data contains no offers, so we cannot run a real trial. We <b>simulated</b> one to learn how '
  'such a trial behaves and how big it must be.')
H2('Step 1–3: a practice trial with no offer')
bullets(['Took the <b>205</b> test customers with risk ≥ 0.57 (73.7% of them really left).',
         'Randomly split them (seed 42): <b>102 "offer"</b> and <b>103 "no offer"</b>. Nobody actually received an offer.',
         'Result: 72.5% vs 74.8% left, a gap of 2.2 points, with <b>p = 0.72</b>: <b>no detectable effect</b>, as expected.'])
P('<b>Where did the 2.2-point gap come from if nothing was offered?</b> Pure luck of the split. Shuffling 151 leavers '
  'into two groups never divides them perfectly evenly: here 74 landed in one group and 77 in the other. Like flipping '
  'a coin 100 times twice and getting 48 then 53 heads. The test correctly called it chance, and the 95% range '
  '(−14.1 to +9.8 points) shows how much luck alone can move a trial this small.')
H2('Step 4–5: could this trial spot a real effect?')
P('<b>Power</b> is the chance a trial detects an effect that really exists. We calculated it with a standard formula '
  'and double-checked by running <b>2,000 fake trials</b> for each effect size, in which each leaver in the offer group '
  'was randomly "saved" with the given probability.')
table([['If the offer really saves…', 'Chance a 100-per-group trial notices', 'Fake trials that detected it',
        'People needed per group (80% chance)'],
       ['0% (does nothing)', '–', '2% (rare false alarms)', '–'],
       ['5% of leavers', '9%', '9%', '2,341'], ['10% of leavers', '21%', '22%', '606'],
       ['20% of leavers', '61%', '61%', '160'], ['30% of leavers', '91%', '90%', '74']], [38, 46, 44, 46], hl=[3])
fig(os.path.join(SHOTS, 'C4_trial_power.png'), 'Chance of detecting the offer\'s effect as the trial grows. The dotted '
    'line is our trial size (102 per group); the dashed line is the 80% standard.', 160)
box('Key takeaway.', 'A small trial that shows nothing does <b>not</b> prove the offer fails: with 100 per group it '
    'would miss a real 10% effect about 4 times in 5. Plan about <b>600 customers per group</b> (1,200 in total).')
box('Be careful.', 'This is a simulation. It shows how to design the trial, not whether our offer works. Only the '
    'company can run the real trial, with real offers. About 1,025 customers in the whole base have a risk of 0.57 or '
    'more, so the trial needs a slightly lower cutoff or a few months of new high-risk customers.', WARNBG, WARNLINE)
faq([
    ('Isn\'t the simulation circular? You tell it the offer saves 10% and it finds 10%.',
     'Yes, for the size of the effect, and that is why we never use it as evidence that the offer works. Its purpose '
     'is planning: it answers "if the effect were 10%, how big must the trial be to see it?"'),
    ('What does p = 0.72 mean?',
     'If the offer truly did nothing, a gap as large as ours would appear by chance about 72% of the time. So the gap '
     'gives no evidence of an effect. Below 0.05 is the usual line for "unlikely to be chance".'),
    ('Why is 80% power the standard?',
     'It is the conventional balance between the cost of a bigger trial and the risk of missing a real effect: a '
     'well-designed trial should detect a real effect at least 4 times out of 5.'),
    ('Why not just send the offer to everyone at risk and see what happens?',
     'Without a control group you cannot separate the offer\'s effect from customers who would have stayed anyway. '
     'You might credit the offer for loyalty that was already there, and keep paying for an offer that does nothing.'),
    ('How does the trial connect to profit?',
     'The trial measures the real success rate. C2 needs at least 22.5% to break even, which a 100-per-group trial '
     'can barely see. Once the real rate is known, it replaces the 30% placeholder and the C2 tables give the right '
     'cutoff and profit.'),
])

# ================================================================ 16
H1(16, 'Limitations and what we would do next')
bullets(['<b>One snapshot in time:</b> no customer history, so we find patterns, not causes.',
         '<b>Placeholder business numbers:</b> margin, offer cost and success rate are assumptions until the company '
         'supplies real figures and runs a trial.',
         '<b>No offers in the data:</b> the trial in C4 is a design simulation, not evidence.',
         '<b>Fairness:</b> seniors and single customers get more false alarms; this must be managed and monitored.',
         '<b>Model drift:</b> customer behaviour changes; the model should be re-checked and retrained regularly.'])
H2('Next steps for the company')
bullets(['Run a randomised trial of about 1,200 high-risk customers (600 per group) to measure the real success rate.',
         'Replace the placeholder margin, cost and success rate, and re-read the best cutoff from the C2 tables.',
         'Start with segment C1 (new fiber, no contract): half the leavers, 57% of lost revenue.',
         'Use soft, opt-in offers, review senior flags by hand, and track false alarms by group.',
         'Collect customer history (contract renewals, service calls) so causes can be studied, not just patterns.'])
faq([
    ('What is the single biggest weakness of this project?',
     'The business numbers behind the profit calculation are assumptions. The model is solid, but whether a campaign '
     'makes money depends on the real offer success rate, which only a trial can measure.'),
    ('Could the model be wrong in a way you have not noticed?',
     'It could miss customers whose reasons for leaving are not in the data (moving house, a competitor\'s deal). '
     'That is why recall is about 50% at the default cutoff, and why results should be monitored once it is live.'),
    ('If you had more time, what would you add?',
     'Customer history over time, a real randomised trial, and a regular retraining schedule. With more data, '
     'methods beyond the course (such as ensembles) could also be tested.'),
    ('Is any of this unique to telecoms?',
     'The approach is general: predict risk, choose the cutoff by profit, check fairness, and prove the action works '
     'with a trial. It applies to banks, subscriptions or insurance just as well.'),
])

# ================================================================ 17
H1(17, 'Final conclusions')
table([['Area', 'Conclusion'],
       ['Who leaves', 'New customers on month-to-month contracts, especially on fiber with bills of $70+. Contract type and the first year matter most.'],
       ['Model', 'Logistic Regression, test AUC 0.847. Five models scored within 0.02 of each other; the simplest, most explainable one won on validation.'],
       ['Preparation vs tuning', 'Sound preparation makes the model trustworthy; tuning gives the real gain.'],
       ['Segments', 'Three types of leavers; "new fiber, no contract" is half of them and 57% of lost revenue.'],
       ['Who to target', 'Not everyone (−$41k). With current assumptions, customers with risk ≥ 0.57 ($3,397 on the test group, about $17k overall). The offer must keep at least 22.5% of leavers.'],
       ['Fairness', 'Seniors and single customers get 3.5–16× more false alarms. Keep one cutoff, use gentle opt-in offers, review senior flags, monitor.'],
       ['Proving it works', 'Run a randomised trial with about 600 customers per group before rolling out; never judge an offer from a small trial.']],
      [38, 136])
box('In one sentence.', 'The model reliably finds who is likely to leave; turning that into profit depends on targeting '
    'only high-risk customers, using a cheap and gentle offer, checking fairness, and proving the offer works with a '
    'properly sized trial.')

# ================================================================ APPENDIX
H1('A', 'Glossary')
gl = [
    ('Accuracy', 'Share of all predictions that are correct. Misleading when one outcome is much more common.'),
    ('AUC', 'Chance the model gives a random leaver a higher risk score than a random stayer. 0.5 = coin flip, 1 = perfect.'),
    ('Break-even rate', 'How often an offer must work for the money it saves to cover its cost.'),
    ('Catch rate (recall)', 'Share of real leavers the model flags.'),
    ('Churn', 'A customer leaving the company.'),
    ('Confusion matrix', 'Table of correct catches, missed leavers, false alarms and correct "stays".'),
    ('Cutoff', 'Risk level above which a customer is flagged as "will leave".'),
    ('Data leakage', 'Information from the test group sneaking into training, making scores look better than they are.'),
    ('Epoch', 'One full pass of a neural network through the training data.'),
    ('False alarm (false positive)', 'A loyal customer wrongly flagged as a leaver.'),
    ('Feature / target', 'Facts used to predict / the answer being predicted.'),
    ('k-Means', 'Method that groups similar customers into k clusters without using any answers.'),
    ('kNN', 'Predicts from the k most similar past customers.'),
    ('Normalising', 'Putting numbers on a similar scale so none dominates because of its units.'),
    ('One-hot encoding', 'Turning a category into separate yes/no columns.'),
    ('Overfitting', 'Memorising the training data instead of learning general patterns.'),
    ('p-value', 'Chance of seeing a result at least this large if there were really no effect.'),
    ('Power', 'Chance a trial detects an effect that really exists.'),
    ('Precision', 'Of the customers flagged, share who really leave.'),
    ('Proxy', 'A column that indirectly reveals another one (Dependents partly reveals age).'),
    ('Randomised trial', 'Randomly giving some customers the offer and comparing them with those who did not get it.'),
    ('Regularisation', 'A restraint that stops a model leaning too hard on any one fact.'),
    ('Seed', 'Starting number for randomness, so results can be repeated exactly.'),
    ('Silhouette', 'Score of how clearly separated clusters are (higher is better).'),
    ('Stratified split', 'A split that keeps the same share of leavers in every group.'),
    ('Training / validation / test', 'Learning group / decision-making group / final one-time check.'),
]
table([['Term', 'Meaning']] + [[f'<b>{a}</b>', b] for a, b in gl], [45, 129])


doc = GuideDoc(OUT)
doc.multiBuild(story)
print('wrote', os.path.abspath(OUT))
