"""Supplementary Fig. 5: distinctive vocabulary of abstracts by income group of the lead affiliation.

Method: weighted log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi & Quinn 2008),
computed on document frequencies of words and two-word phrases in title, keywords and abstract.
Excluded systematically: (1) every word in the conference theme and topic titles (they echo the call),
(2) country, region and nationality words, (3) generic research-reporting words. Terms must occur in
at least 8 abstracts. Writes figures/fig6_language_income.pdf/.png and outputs/language_income.csv
"""
import os, re, csv, math, collections
import matplotlib
matplotlib.use('Agg')
import fontsetup  # Google Sans
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10**9)
SRC = {r['ID']: r for r in csv.DictReader(open(os.path.join(HERE, '..', 'GSC2027_Abstract_Submissions_Master.csv'), encoding='utf-8-sig'))}
ROWS = list(csv.DictReader(open(os.path.join(HERE, 'outputs', 'coded_abstracts.csv'))))

REPORTING = set("""a about above across after again against all also among an and any are as at be because been before being
between both but by can could did do does doing during each few for from further had has have having here how i if in into is it
its itself just more most my no nor not of off on once only or other our out over own same should so some such than that the
their them then there these they this those through to too under until up very was we were what when where which while who whom
why will with would you your study studies paper research results result using based used method methods data analysis findings
approach approaches aims aim examine examines examined analyse analyses analysed analyze analyzes analyzed shows show showed
shown concludes conclude conclusion objective objectives provide provides providing focuses focused focus article discuss
discusses discussed highlight highlights highlighted well new one two three four five may might must across including within
among present presents presented towards toward however furthermore moreover significant significantly case cases table figure
section author authors al first second need needs different order many key main important specific various potential role roles
number due high higher level levels process processes context also often thus therefore whereas yet via per like make makes made
making use uses explore explores explored investigate investigates investigated understanding understand identify identifies
identified current recent future increasing increased increase growing include includes particularly especially address
addresses addressing contribute contributes contribution contributions offers offer insights insight framework frameworks review
proposed propose proposes period associated indicate indicates statistics statistical trends trend project projects exploring
rapid employed people evidence outcomes outcome effects effect impact impacts factors factor significant across year years
time total among model models paper sample survey respondents participants percent
respectively whether widely argue argues argued needed short long developed open university universities""".split())
PLACES = set()
for r in SRC.values():
    for c in re.split(r'[;,]', r['All_Countries'] + ';' + r['Primary_Country']):
        PLACES.update(w for w in re.findall(r'[a-z]+', c.lower()) if len(w) > 2)
PLACES.update("""africa african africans asia asian europe european eu america american americas latin caribbean pacific
dutch german british english indian chinese indonesian ghanaian nigerian nepali nepalese bangladeshi pakistani kenyan ugandan
brazilian japanese korean thai vietnamese malaysian filipino south southern north northern east eastern west western global
countries country national regional region regions netherlands groningen province provinces district districts state states
city cities""".split())
CALL = set()
for r in SRC.values():
    CALL.update(re.findall(r'[a-z]+', (r['Theme_Title'] + ' ' + r['Topic_Title']).lower()))
DROP = REPORTING | PLACES | CALL


def tokens(text):
    w = [x.strip('-') for x in re.findall(r"[a-z][a-z\-]+", text.lower())]
    w = [x for x in w if len(x) > 3]
    uni = [x for x in w if x not in DROP]
    bi = [f'{a} {b}' for a, b in zip(w, w[1:]) if a not in DROP and b not in DROP]
    return set(uni + bi)


docs = {r['ID']: tokens(SRC[r['ID']]['Title'] + ' ' + SRC[r['ID']]['Keywords'] + ' ' + SRC[r['ID']]['Abstract_Text']) for r in ROWS}
allc = collections.Counter(t for d in docs.values() for t in d)
prior = {w: 0.01 * v for w, v in allc.items()}
grp = lambda lab: collections.Counter(t for r in ROWS if r['Income'] == lab for t in docs[r['ID']])
A, B = grp('Low & middle income'), grp('High income')
nA, nB, a0 = sum(A.values()), sum(B.values()), sum(prior.values())
z = {}
for w in allc:
    if A[w] + B[w] < 8:
        continue
    p = prior[w]
    d = math.log((A[w] + p) / (nA + a0 - A[w] - p)) - math.log((B[w] + p) / (nB + a0 - B[w] - p))
    z[w] = d / math.sqrt(1 / (A[w] + p) + 1 / (B[w] + p))
ranked = sorted(z.items(), key=lambda x: x[1])
with open(os.path.join(HERE, 'outputs', 'language_income.csv'), 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['term', 'z', 'n_LMIC', 'n_HI'])
    for w, v in ranked: wr.writerow([w, round(v, 2), A[w], B[w]])

K = 14
lo = ranked[-K:]; hi = ranked[:K][::-1]
BLUE, ORANGE, INK, GRID = '#2a78d6', '#eb6834', '#2b2b29', '#e1e0d9'
plt.rcParams.update({'font.size': 7, 'pdf.fonttype': 42, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#c3c2b7'})
fig, axs = plt.subplots(1, 2, figsize=(183 / 25.4, 72 / 25.4), gridspec_kw={'wspace': 0.55})
for ax, items, col, title in [(axs[0], lo[::-1], ORANGE, 'Distinctive of low- and middle-income countries'),
                              (axs[1], [(w, -v) for w, v in hi], BLUE, 'Distinctive of high-income countries')]:
    items = sorted(items, key=lambda x: x[1])  # ascending, so the largest bar is drawn at the top
    ws = [w for w, _ in items]; vs = [v for _, v in items]
    ax.barh(range(len(ws)), vs, color=col, height=0.62, edgecolor='white', lw=0.5)
    ax.set_yticks(range(len(ws))); ax.set_yticklabels(ws, fontsize=6.8, color=INK)
    ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.set_xlabel('Distinctiveness (log-odds z-score)', fontsize=6.5)
    ax.set_title(title, fontsize=7.5, fontweight='bold', loc='left', color=INK)
xmax = max(abs(v) for _, v in lo + hi) * 1.08
for ax in axs: ax.set_xlim(0, xmax)
fig.savefig(os.path.join(HERE, 'figures', 'fig6_language_income.pdf'), bbox_inches='tight')
fig.savefig(os.path.join(HERE, 'figures', 'fig6_language_income.png'), dpi=300, bbox_inches='tight')
print('LMIC:', [w for w, _ in lo[::-1]]); print('HI:  ', [w for w, _ in hi])
