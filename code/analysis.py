"""Analysis + figures for the Nature Sustainability Analysis manuscript.
Run after sdg_coding.py:  python3 analysis.py
Writes figures/*.pdf (+ .png previews) and outputs/stats.json, outputs/*.csv
"""
import os, json, collections, itertools
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import fontsetup  # registers static Google Sans instances
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import fisher_exact
from sdg_coding import SDG_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'outputs'); FIG = os.path.join(HERE, 'figures')
os.makedirs(FIG, exist_ok=True)

# palette (validated reference instance; light mode, print)
BLUE, ORANGE, GREY_TXT, MUTED = '#2a78d6', '#eb6834', '#3d3d3a', '#73726c'
GRID, AXIS = '#e1e0d9', '#c3c2b7'
SEQ = LinearSegmentedColormap.from_list('seq', ['#f7f9fc', '#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b'])
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Google Sans', 'Arial', 'DejaVu Sans'],
    'font.size': 7, 'axes.titlesize': 8, 'axes.labelsize': 7, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5,
    'axes.edgecolor': AXIS, 'axes.labelcolor': GREY_TXT, 'xtick.color': MUTED, 'ytick.color': GREY_TXT,
    'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'legend.frameon': False,
    'legend.fontsize': 6.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left'})
MM = 1 / 25.4  # Nature: single column 89 mm, double 183 mm

THEMES = {
 '1': 'T1 Lessons from SDGs\nbeyond 2030', '2': 'T2 Resilience across\nnatural & human systems',
 '3': 'T3 Climate–development\nnexus', '4': 'T4 Health, well-being &\nsocietal foundations',
 '5': 'T5 AI, big data &\ndigitalization'}
THEMES_1L = {k: v.replace('\n', ' ') for k, v in THEMES.items()}
SDG_SHORT = {g: f'{g} {n}' for g, n in SDG_NAMES.items()}

df = pd.read_csv(os.path.join(OUT, 'coded_abstracts.csv'), dtype=str).fillna('')
N = len(df)
for g in range(1, 18):
    df[f'S{g}'] = df['SDGs'].apply(lambda s: str(g) in s.split(';')).astype(int)
S = [f'S{g}' for g in range(1, 18)]
stats = {'n': N}

def save(fig, name):
    fig.savefig(os.path.join(FIG, name + '.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(FIG, name + '.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)

# descriptive stats
stats['n_countries'] = int(df.loc[df.Country != 'Unknown', 'Country'].nunique())
stats['regions'] = df.Region.value_counts().to_dict()
stats['income'] = df.Income.value_counts().to_dict()
stats['themes'] = df.Theme.value_counts().sort_index().to_dict()
stats['top_countries'] = df.Country.value_counts().head(10).to_dict()
stats['uncoded'] = int((df.SDGs == '').sum())
stats['mean_sdgs'] = round(df.N_SDGs.astype(int).mean(), 2)
stats['multi_sdg_share'] = round(100 * (df.N_SDGs.astype(int) >= 2).mean(), 1)
stats['explicit_sdg_share'] = round(100 * (df.Explicit_SDGs != '').mean(), 1)
stats['sdg_general_share'] = round(100 * (df.SDG_general == '1').mean(), 1)
stats['interlinkage_share'] = round(100 * (df.Mentions_interlinkage == '1').mean(), 1)
stats['post2030_share'] = round(100 * (df.Mentions_post2030 == '1').mean(), 1)
sdg_any = {g: int(df[f'S{g}'].sum()) for g in range(1, 18)}
sdg_pri = df.Primary_SDG.value_counts().to_dict()
stats['sdg_any_pct'] = {g: round(100 * v / N, 1) for g, v in sdg_any.items()}
stats['sdg_primary'] = {int(k): int(v) for k, v in sdg_pri.items() if k}
lev = collections.Counter(l for x in df.Levers for l in x.split(';') if l)
stats['levers_pct'] = {k: round(100 * v / N, 1) for k, v in lev.most_common()}
meth = collections.Counter(m for x in df.Methods for m in x.split(';') if m)
stats['methods_pct'] = {k: round(100 * v / N, 1) for k, v in meth.most_common()}
# Planet-people-prosperity-peace-partnership (5P) grouping
FIVE_P = {'People': [1, 2, 3, 4, 5, 6], 'Prosperity': [7, 8, 9, 10, 11], 'Planet': [12, 13, 14, 15],
          'Peace': [16], 'Partnership': [17]}
stats['five_p_pct'] = {p: round(100 * df[[f'S{g}' for g in gs]].max(axis=1).mean(), 1) for p, gs in FIVE_P.items()}

# Fig 1: SDG attention
order = sorted(range(1, 18), key=lambda g: sdg_any[g])
fig, ax = plt.subplots(figsize=(89 * MM, 78 * MM))
y = np.arange(17)
anyv = [100 * sdg_any[g] / N for g in order]
priv = [100 * sdg_pri.get(str(g), 0) / N for g in order]
ax.barh(y, anyv, height=0.62, color='#9ec5f4', label='Addressed (any)', edgecolor='white', linewidth=0.6)
ax.barh(y, priv, height=0.62, color=BLUE, label='Primary SDG', edgecolor='white', linewidth=0.6)
for yi, v in zip(y, anyv):
    ax.text(v + 0.6, yi, f'{v:.0f}%', va='center', fontsize=6, color=GREY_TXT)
ax.set_yticks(y); ax.set_yticklabels([SDG_SHORT[g] for g in order])
ax.set_xlabel('Share of abstracts (%)'); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
ax.legend(loc='lower right'); ax.set_xlim(0, max(anyv) * 1.15)
save(fig, 'fig1_sdg_attention')

# Fig 2: theme x SDG heatmap
M = df.groupby('Theme')[S].mean() * 100
M.columns = range(1, 18)
pd.DataFrame(M).to_csv(os.path.join(OUT, 'theme_by_sdg_pct.csv'))
stats['theme_top_sdgs'] = {t: [int(g) for g in M.loc[t].sort_values(ascending=False).index[:3]] for t in M.index}
fig, ax = plt.subplots(figsize=(183 * MM, 62 * MM))
im = ax.imshow(M.values, cmap=SEQ, aspect='auto', vmin=0, vmax=60)
for i in range(M.shape[0]):
    for j in range(17):
        v = M.values[i, j]
        ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=6,
                color='white' if v > 35 else GREY_TXT)
ax.set_xticks(range(17)); ax.set_xticklabels([str(g) for g in range(1, 18)]); ax.set_xlabel('SDG')
ax.set_yticks(range(5)); ax.set_yticklabels([f"{THEMES[t]} (n={int((df.Theme == t).sum())})" for t in M.index])
ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
ax.set_xticks(np.arange(-.5, 17), minor=True); ax.set_yticks(np.arange(-.5, 5), minor=True)
ax.grid(which='minor', color='white', lw=1.5); ax.tick_params(which='minor', length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.set_label('% of abstracts in theme'); cb.outline.set_visible(False)
save(fig, 'fig2_theme_sdg_heatmap')

# Fig 3: SDG co-occurrence (lift)
X = df[S].values
co = X.T @ X
p = X.mean(axis=0)
lift = np.full((17, 17), np.nan)
pairs = []
for i, j in itertools.combinations(range(17), 2):
    if co[i, j] >= 3:
        lift[j, i] = (co[i, j] / N) / (p[i] * p[j])
    pairs.append((i + 1, j + 1, int(co[i, j])))
stats['top_pairs'] = sorted(pairs, key=lambda x: -x[2])[:10]
stats['n_pairs_never'] = int(sum(1 for a, b, c in pairs if c == 0))
fig, ax = plt.subplots(figsize=(110 * MM, 98 * MM))
DIV = LinearSegmentedColormap.from_list('div', ['#e34948', '#f0efec', BLUE])
logl = np.log2(lift)
im = ax.imshow(logl, cmap=DIV, vmin=-2, vmax=2)
for i in range(17):
    for j in range(17):
        if j < i:
            c = co[i, j]
            if c == 0:
                ax.text(j, i, '0', ha='center', va='center', fontsize=4.8, color=MUTED)
            elif c >= 3:
                ax.text(j, i, str(c), ha='center', va='center', fontsize=4.8,
                        color='white' if abs(logl[i, j]) > 1.3 else GREY_TXT)
ax.set_xticks(range(17)); ax.set_xticklabels(range(1, 18)); ax.set_yticks(range(17)); ax.set_yticklabels(range(1, 18))
ax.set_xlabel('SDG'); ax.set_ylabel('SDG'); ax.tick_params(length=0)
[s.set_visible(False) for s in ax.spines.values()]
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, ticks=[-2, -1, 0, 1, 2])
cb.ax.set_yticklabels(['¼×', '½×', '1×', '2×', '4×']); cb.set_label('Co-occurrence vs. random expectation (lift)')
cb.outline.set_visible(False)
save(fig, 'fig3_sdg_cooccurrence')

# Fig 4: high-income vs low/middle-income
hi = df[df.Income == 'High income']; lmi = df[df.Income == 'Low & middle income']
rows = []
for g in range(1, 18):
    a, b = int(hi[f'S{g}'].sum()), int(lmi[f'S{g}'].sum())
    _, pv = fisher_exact([[a, len(hi) - a], [b, len(lmi) - b]])
    rows.append((g, 100 * a / len(hi), 100 * b / len(lmi), pv))
R = pd.DataFrame(rows, columns=['SDG', 'HI', 'LMI', 'p'])
# Benjamini–Hochberg
R = R.sort_values('p'); m = len(R); R['q'] = (R.p * m / np.arange(1, m + 1))[::-1].cummin()[::-1].clip(upper=1)
R['diff'] = R.LMI - R.HI
R.to_csv(os.path.join(OUT, 'income_comparison.csv'), index=False)
stats['n_hi'], stats['n_lmi'] = len(hi), len(lmi)
stats['income_sig'] = R[R.q < 0.05][['SDG', 'HI', 'LMI', 'q']].round(3).to_dict('records')
R = R.sort_values('diff')
fig, ax = plt.subplots(figsize=(89 * MM, 82 * MM))
yy = np.arange(17)
for yi, (_, r) in zip(yy, R.iterrows()):
    ax.plot([r.HI, r.LMI], [yi, yi], color=AXIS, lw=1.2, zorder=1)
ax.scatter(R.HI, yy, s=22, color=BLUE, label=f'High-income (n={len(hi)})', zorder=2, edgecolor='white', lw=0.8)
ax.scatter(R.LMI, yy, s=22, color=ORANGE, label=f'Low- & middle-income (n={len(lmi)})', zorder=3, edgecolor='white', lw=0.8)
ax.set_yticks(yy); ax.set_yticklabels([SDG_SHORT[int(g)] + (' *' if q < 0.05 else '') for g, q in zip(R.SDG, R.q)])
ax.set_xlabel('Share of abstracts (%)'); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
ax.legend(loc='lower center', bbox_to_anchor=(0.4, 1.0), ncol=2, handletextpad=0.2, columnspacing=1.0)
save(fig, 'fig4_income_comparison')

# Fig 5: transformation levers & evidence types by theme
LEV = ['Governance', 'Economy & finance', 'Science & technology', 'Individual & collective action', 'Capacity building']
METH = ['Qualitative / case study', 'Modelling / quantitative', 'Conceptual / policy analysis', 'Review / synthesis']
for L in LEV: df['L_' + L] = df.Levers.apply(lambda s: L in s.split(';')).astype(int)
for Mt in METH: df['M_' + Mt] = df.Methods.apply(lambda s: Mt in s.split(';')).astype(int)
A = df.groupby('Theme')[['L_' + l for l in LEV]].mean() * 100
B = df.groupby('Theme')[['M_' + m for m in METH]].mean() * 100
stats['levers_by_theme'] = A.round(1).to_dict()
fig, axs = plt.subplots(1, 2, figsize=(183 * MM, 58 * MM), gridspec_kw={'width_ratios': [5, 4], 'wspace': 0.08})
for ax, D, labels, title in [(axs[0], A, LEV, 'a  Transformation levers (GSDR 2023)'),
                             (axs[1], B, METH, 'b  Evidence type')]:
    im = ax.imshow(D.values, cmap=SEQ, aspect='auto', vmin=0, vmax=100)
    for i in range(D.shape[0]):
        for j in range(D.shape[1]):
            v = D.values[i, j]
            ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=6.5, color='white' if v > 55 else GREY_TXT)
    ax.set_xticks(range(len(labels))); ax.set_xticklabels([l.replace(' & ', ' &\n').replace(' / ', ' /\n').replace('Capacity building', 'Capacity\nbuilding').replace('Individual &\ncollective action', 'Individual &\ncollective\naction') for l in labels])
    ax.set_title(title, pad=6); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
axs[0].set_yticks(range(5)); axs[0].set_yticklabels([THEMES_1L[t] for t in A.index]); axs[1].set_yticks([])
cb = fig.colorbar(im, ax=axs, fraction=0.02, pad=0.01); cb.set_label('% of abstracts in theme'); cb.outline.set_visible(False)
save(fig, 'fig5_levers_methods')

# region x theme table for SI
pd.crosstab(df.Region, df.Theme, margins=True).to_csv(os.path.join(OUT, 'region_by_theme.csv'))
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w'), indent=1, default=str)
print(json.dumps(stats, indent=1, default=str))
