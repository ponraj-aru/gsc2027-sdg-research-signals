"""Global maps and action-area figures for the Perspective.
Run after sdg_coding.py:  python3 maps.py
Writes figures/p_*.pdf/.png and outputs/action_areas_*.csv, outputs/stats_perspective.json
"""
import os, json, math
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import fontsetup  # registers static Google Sans instances
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, LinearSegmentedColormap
from matplotlib.patches import Patch, Wedge, Circle
from sdg_coding import SDG_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, FIG = os.path.join(HERE, 'outputs'), os.path.join(HERE, 'figures')
os.makedirs(FIG, exist_ok=True)
MM = 1 / 25.4

# palette (validated order, light mode)
INK, MUTED, GRID = '#2b2b29', '#6f6e69', '#e1e0d9'
OCEAN, NODATA, BORDER = '#eef3f6', '#e4e2dc', '#ffffff'
# Action areas: GSDR 2019 six entry points + governance/partnerships as cross-cutting lever
AREAS = [  # (name, short label, SDGs, colour); order follows the validated palette
    ('Urban & infrastructure',            'Urban & infra.',   [9, 11],       '#2f6f9f'),
    ('Food systems & nutrition',          'Food systems',     [2],           '#7c9a32'),
    ('Human well-being & capabilities',   'Well-being',       [1, 3, 4, 5],  '#c0587e'),
    ('Energy decarbonization & climate',  'Energy & climate', [7, 13],       '#d9822b'),
    ('Sustainable & just economies',      'Just economies',   [8, 10, 12],   '#b5453a'),
    ('Environmental commons',             'Env. commons',     [6, 14, 15],   '#1a9578'),
    ('Governance & partnerships',         'Governance',       [16, 17],      '#7b5ea7'),
]
A_NAMES = [a[0] for a in AREAS]; A_COL = {a[0]: a[3] for a in AREAS}; A_SHORT = {a[0]: a[1] for a in AREAS}
SDG2AREA = {g: a[0] for a in AREAS for g in a[2]}
SEQ = ['#dbeaec', '#a9cfd3', '#6fb0b8', '#3a8b98', '#1d6475', '#0f4152']  # muted teal ramp

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Google Sans', 'Arial', 'DejaVu Sans'],
    'font.size': 7, 'axes.titlesize': 8, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
    'axes.edgecolor': '#c3c2b7', 'axes.labelcolor': INK, 'xtick.color': MUTED, 'ytick.color': INK,
    'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'legend.frameon': False})

REGION7 = {
 'Europe & Central Asia': ['Austria','Belgium','Bulgaria','Cyprus','Czech Republic','Denmark','Estonia','Finland','France',
    'Germany','Greece','Hungary','Ireland','Italy','Moldova','Netherlands','Poland','Portugal','Romania','Slovakia','Spain',
    'Sweden','Switzerland','United Kingdom','Azerbaijan'],
 'North America': ['United States', 'Canada'],
 'Latin America & Caribbean': ['Argentina','Brazil','Ecuador','Mexico','Uruguay','Venezuela'],
 'Sub-Saharan Africa': ['Benin','Burkina Faso','Cameroon','DR Congo','Ethiopia','Ghana','Kenya','Malawi','Mozambique',
    'Nigeria','South Africa','Tanzania','The Gambia','Uganda','Zimbabwe','Sudan'],
 'Middle East & North Africa': ['Egypt','Iran','Israel','Kuwait','Lebanon','Morocco','Oman','Saudi Arabia','Turkey',
    'United Arab Emirates','Yemen'],
 'South Asia': ['Afghanistan','Bangladesh','India','Nepal','Pakistan','Sri Lanka'],
 'East Asia & Pacific': ['Australia','China','Indonesia','Japan','Malaysia','New Zealand','Philippines','Singapore',
    'South Korea','Taiwan','Thailand','Vietnam'],
}
C2R7 = {c: r for r, cs in REGION7.items() for c in cs}
REG_ORDER = list(REGION7)
NE_ALIAS = {'Czech Republic': 'Czechia', 'DR Congo': 'Dem. Rep. Congo', 'The Gambia': 'Gambia',
            'United States': 'United States of America'}

# data
df = pd.read_csv(os.path.join(OUT, 'coded_abstracts.csv'), dtype=str).fillna('')
df['Region7'] = df.Country.map(C2R7).fillna('Unknown')
for a in A_NAMES:
    gs = [g for g, ar in SDG2AREA.items() if ar == a]
    df[a] = df.SDGs.apply(lambda s, gs=gs: any(str(g) in s.split(';') for g in gs)).astype(int)
df['Primary_area'] = df.Primary_SDG.apply(lambda g: SDG2AREA.get(int(g), '') if g else '')
N = len(df); known = df[df.Region7 != 'Unknown']

stats = {'n': N, 'n_known_region': len(known)}
stats['area_global_pct'] = {a: round(100 * df[a].mean(), 1) for a in A_NAMES}
reg_n = known.Region7.value_counts().reindex(REG_ORDER)
stats['region_n'] = reg_n.to_dict()
share = known.groupby('Region7')[A_NAMES].mean().reindex(REG_ORDER) * 100
share.round(1).to_csv(os.path.join(OUT, 'action_areas_by_region_pct.csv'))
stats['region_area_pct'] = share.round(1).to_dict('index')
# primary-area composition (sums to 100% of coded abstracts), used for donuts
prim = known[known.Primary_area != ''].groupby('Region7').Primary_area.value_counts(normalize=True).unstack(fill_value=0)
prim = prim.reindex(index=REG_ORDER, columns=A_NAMES, fill_value=0) * 100
prim.round(1).to_csv(os.path.join(OUT, 'primary_area_by_region_pct.csv'))
stats['region_primary_area_pct'] = prim.round(1).to_dict('index')
# relative emphasis (region share / global share among known)
glob = known[A_NAMES].mean() * 100
emph = share.div(glob, axis=1)
stats['region_top_emphasis'] = {r: emph.loc[r].sort_values(ascending=False).index[:2].tolist() for r in REG_ORDER}
stats['region_low_emphasis'] = {r: emph.loc[r].sort_values().index[:2].tolist() for r in REG_ORDER}

# country-level
cn = df[df.Country != 'Unknown'].groupby('Country').size()
cdom = df[(df.Country != 'Unknown') & (df.Primary_area != '')].groupby('Country').Primary_area.agg(lambda s: s.value_counts().index[0])
cdom_share = df[(df.Country != 'Unknown') & (df.Primary_area != '')].groupby('Country').Primary_area.agg(lambda s: round(100 * s.value_counts().iloc[0] / len(s)))

world = gpd.read_file(os.path.join(HERE, 'data', 'ne_110m_admin_0_countries.geojson'))
world = world[world.ADMIN != 'Antarctica']
ROB = 'ESRI:54030'
world = world.to_crs(ROB)
name2n = {NE_ALIAS.get(c, c): v for c, v in cn.items()}
world['n'] = world.NAME.map(name2n).fillna(world.ADMIN.map(name2n))
world['dom'] = world.NAME.map({NE_ALIAS.get(c, c): v for c, v in cdom.items()})
world['dom'] = world['dom'].fillna(world.ADMIN.map({NE_ALIAS.get(c, c): v for c, v in cdom.items()}))

from pyproj import Transformer
TR = Transformer.from_crs('EPSG:4326', ROB, always_xy=True)
def proj(lon, lat): return TR.transform(lon, lat)

def base_map(ax):
    # graticule-free ocean: draw a Robinson outline
    lons = np.r_[np.full(100, -180), np.linspace(-180, 180, 100), np.full(100, 180), np.linspace(180, -180, 100)]
    lats = np.r_[np.linspace(-58, 85, 100), np.full(100, 85), np.linspace(85, -58, 100), np.full(100, -58)]
    x, y = TR.transform(lons, lats)
    ax.fill(x, y, color=OCEAN, zorder=0, lw=0)
    ax.set_xlim(min(x), max(x)); ax.set_ylim(min(y), max(y))
    ax.set_axis_off(); ax.set_aspect('equal')

def save(fig, name):
    fig.savefig(os.path.join(FIG, name + '.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(FIG, name + '.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)

# ======== Fig 1: where the abstracts come from + what each region works on ========
BINS = [1, 2, 5, 10, 25, 50, 1000]; LAB = ['1', '2–4', '5–9', '10–24', '25–49', '≥50']
cmap = ListedColormap(SEQ); norm = BoundaryNorm(BINS, cmap.N)
ANCHOR = {  # donut centre (lon, lat) and label side
 'Europe & Central Asia': (12, 49, 'left'), 'North America': (-100, 44, 'below'),
 'Latin America & Caribbean': (-60, -14, 'below'), 'Sub-Saharan Africa': (20, -2, 'below'),
 'Middle East & North Africa': (50, 26, 'rightup'), 'South Asia': (80, 8, 'below'),
 'East Asia & Pacific': (126, 24, 'below')}

fig = plt.figure(figsize=(183 * MM, 196 * MM))
axA = fig.add_axes([0.0, 0.5, 1.0, 0.47]); axB = fig.add_axes([0.0, 0.0, 1.0, 0.47])
axA.set_anchor('S'); axB.set_anchor('N')
for ax in (axA, axB): base_map(ax)
world[world.n.isna()].plot(ax=axA, color=NODATA, edgecolor=BORDER, lw=0.3)
world[world.n.notna()].plot(ax=axA, column='n', cmap=cmap, norm=norm, edgecolor=BORDER, lw=0.3)
sx, sy = proj(103.8, 1.35); axA.scatter([sx], [sy], s=10, color=SEQ[0], edgecolor=INK, lw=0.4, zorder=5)
# label leading countries
for c in cn.sort_values(ascending=False).index[:8]:
    row = world[(world.NAME == NE_ALIAS.get(c, c)) | (world.ADMIN == NE_ALIAS.get(c, c))]
    if row.empty: continue
    pt = row.geometry.iloc[0].representative_point()
    off = {'Netherlands': (-2.6e6, 1.4e6), 'Germany': (1.8e6, 1.6e6), 'United Kingdom': (-2.8e6, 0.2e6),
           'Ghana': (-2.6e6, -0.9e6), 'Indonesia': (1.2e6, -1.6e6)}.get(c, (0, 0))
    axA.annotate(f'{c} {cn[c]}', (pt.x, pt.y), (pt.x + off[0], pt.y + off[1]), fontsize=5.6, color=INK,
                 ha='center', va='center', fontweight='bold',
                 arrowprops=dict(arrowstyle='-', color=INK, lw=0.4) if off != (0, 0) else None,
                 bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.75))
handles = [Patch(fc=SEQ[i], ec='none', label=LAB[i]) for i in range(6)] + [Patch(fc=NODATA, ec='none', label='None')]
axA.legend(handles=handles, title='Abstracts (lead affiliation)', loc='lower left', ncol=1, fontsize=6,
           title_fontsize=6.3, bbox_to_anchor=(0.0, 0.02), handlelength=1.2, handleheight=0.9)
axA.set_title(f'a   Who is contributing: {N} abstracts from {len(cn)} countries', x=0.0, y=1.0, fontsize=8.5)

# panel b: donuts of primary action area per region, size ~ sqrt(n)
world.plot(ax=axB, color='#d9dedd', edgecolor=BORDER, lw=0.3)
maxn = reg_n.max()
for r in REG_ORDER:
    lon, lat, side = ANCHOR[r]
    x, y = proj(lon, lat)
    rad = 2.15e6 * math.sqrt(reg_n[r] / maxn) + 0.55e6
    start = 90
    for a in A_NAMES:
        v = prim.loc[r, a]
        if v <= 0: continue
        ang = 360 * v / 100
        axB.add_patch(Wedge((x, y), rad, start - ang, start, width=rad * 0.42, fc=A_COL[a], ec='white', lw=0.7, zorder=4))
        start -= ang
    axB.add_patch(Circle((x, y), rad * 0.58, fc='white', ec='none', zorder=4))
    axB.text(x, y + rad * 0.12, f'{reg_n[r]}', ha='center', va='center', fontsize=7 if rad > 1.6e6 else 6,
             fontweight='bold', color=INK, zorder=5)
    if rad > 1.3e6: axB.text(x, y - rad * 0.28, 'abstracts', ha='center', va='center', fontsize=4.6, color=MUTED, zorder=5)
    top = prim.loc[r].sort_values(ascending=False)
    lab = r.replace(' & ', ' &\n') if len(r) > 18 else r
    txt = f'{lab}\nTop: {A_SHORT[top.index[0]]} ({top.iloc[0]:.0f}%)'
    pos = {'below': (x, y - rad - 0.25e6, 'center', 'top'), 'left': (x - rad - 0.3e6, y, 'right', 'center'),
           'rightup': (x + rad * 0.55, y + rad + 0.25e6, 'left', 'bottom')}[side]
    axB.text(pos[0], pos[1], txt, ha=pos[2], va=pos[3], fontsize=5.6, color=INK, zorder=5, linespacing=1.15,
             bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=0.85))
axB.legend(handles=[Patch(fc=A_COL[a], ec='white', label=a) for a in A_NAMES], loc='lower left', ncol=1,
           fontsize=6, title='Primary action area', title_fontsize=6.3, bbox_to_anchor=(0.0, 0.0), handlelength=1.2)
axB.set_title('b   What each region works on: primary action area of abstracts (donut area scales with abstracts)', x=0.0, y=1.0, fontsize=8.5)
save(fig, 'p_fig1_global_map')

# ======== Fig 2: region x action-area emphasis (bubble matrix) ========
fig, ax = plt.subplots(figsize=(183 * MM, 78 * MM))
cols = REG_ORDER + ['All regions']
M = share.copy(); M.loc['All regions'] = df[A_NAMES].mean() * 100
for j, r in enumerate(cols):
    for i, a in enumerate(A_NAMES):
        v = M.loc[r, a]
        e = v / glob[a] if r != 'All regions' else 1
        ax.scatter(j, i, s=v * 9.5, color=A_COL[a], alpha=0.95 if r != 'All regions' else 0.55,
                   edgecolor='white', lw=0.8, zorder=3)
        ax.text(j + 0.30, i, f'{v:.0f}', va='center', ha='left', fontsize=5.8, color=INK,
                fontweight='bold' if (r != 'All regions' and e >= 1.25 and reg_n.get(r, 0) >= 25) else 'normal')
ax.set_xticks(range(len(cols)))
NL = '\n'
ax.set_xticklabels([c.replace(' & ', ' &' + NL) + NL + f"(n={reg_n[c] if c in reg_n else N})" for c in cols], fontsize=6)
ax.set_yticks(range(len(A_NAMES))); ax.set_yticklabels(A_NAMES, fontsize=6.5)
for t, a in zip(ax.get_yticklabels(), A_NAMES): t.set_color(A_COL[a]); t.set_fontweight('bold')
ax.set_xlim(-0.6, len(cols) - 0.2); ax.set_ylim(len(A_NAMES) - 0.5, -0.5)
ax.axvline(len(cols) - 1.5, color=GRID, lw=0.8)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0); ax.xaxis.tick_top()
ax.text(0, 1.0, '', transform=ax.transAxes)
save(fig, 'p_fig2_region_action_matrix')

# ======== Fig 3: country-level leading action area (countries with >=5 abstracts) ========
fig, ax = plt.subplots(figsize=(183 * MM, 95 * MM)); base_map(ax)
world.plot(ax=ax, color=NODATA, edgecolor=BORDER, lw=0.3)
small = world[world.n.notna() & (world.n < 5)]
small.plot(ax=ax, color='#c9ccca', edgecolor=BORDER, lw=0.3)
big = world[world.n.notna() & (world.n >= 5) & world.dom.notna()]
for a in A_NAMES:
    sub = big[big.dom == a]
    if len(sub): sub.plot(ax=ax, color=A_COL[a], edgecolor=BORDER, lw=0.3)
present = [a for a in A_NAMES if (big.dom == a).any()]
h = [Patch(fc=A_COL[a], label=a) for a in present] + [Patch(fc='#c9ccca', label='1–4 abstracts (not classified)'),
                                                     Patch(fc=NODATA, label='No abstracts')]
ax.legend(handles=h, loc='lower left', fontsize=6, title='Leading primary action area\n(countries with ≥5 abstracts)',
          title_fontsize=6.3, bbox_to_anchor=(0.0, 0.0), handlelength=1.2)
save(fig, 'p_fig3_country_leading_area')
stats['country_leading_area'] = {c: [cdom[c], int(cdom_share[c]), int(cn[c])] for c in cn.index if cn[c] >= 5 and c in cdom}

# ======== Fig 4: SDG attention coloured by action area ========
sdg_pct = {g: 100 * df.SDGs.apply(lambda s: str(g) in s.split(';')).mean() for g in range(1, 18)}
order = sorted(range(1, 18), key=lambda g: sdg_pct[g])
fig, ax = plt.subplots(figsize=(89 * MM, 92 * MM))
for i, g in enumerate(order):
    c = A_COL[SDG2AREA[g]]
    ax.barh(i, sdg_pct[g], height=0.66, color=c, edgecolor='white', lw=0.6)
    ax.text(sdg_pct[g] + 0.6, i, f'{sdg_pct[g]:.0f}%', va='center', fontsize=6, color=INK)
ax.set_yticks(range(17)); ax.set_yticklabels([f'SDG {g}  {SDG_NAMES[g]}' for g in order], fontsize=6.2)
nlow = sum(1 for g in order if sdg_pct[g] < 6)
ax.plot([8.2, 8.6, 8.6, 8.2], [-0.3, -0.3, nlow - 0.7, nlow - 0.7], color='#8a3b2f', lw=0.7)
ax.text(9.1, (nlow - 1) / 2, 'Least studied:\nunder 6% of abstracts', ha='left', va='center', fontsize=5.8,
        color='#8a3b2f', fontstyle='italic')
ax.set_xlabel('Share of abstracts addressing the goal (%)'); ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
ax.set_xlim(0, max(sdg_pct.values()) * 1.14)
used = [a for a in A_NAMES]
ax.legend(handles=[Patch(fc=A_COL[a], label=A_SHORT[a]) for a in used], loc='lower right', fontsize=5.6,
          handlelength=1, ncol=1, bbox_to_anchor=(1.02, 0.02))
save(fig, 'p_fig4_sdg_attention')

json.dump(stats, open(os.path.join(OUT, 'stats_perspective.json'), 'w'), indent=1, default=str)
print(json.dumps({k: stats[k] for k in ['area_global_pct', 'region_n', 'region_top_emphasis', 'region_low_emphasis']}, indent=1))
print(share.round(0).to_string()); print(prim.round(0).to_string())
print({c: v for c, v in stats['country_leading_area'].items()})

# De-identified, abstract-level coded dataset for public release (no titles, no text)
pub = df[['ID', 'Theme', 'Topic', 'Country', 'Region7', 'Income', 'SDGs', 'Primary_SDG', 'N_SDGs', 'Explicit_SDGs',
          'SDG_general', 'Mentions_interlinkage', 'Mentions_post2030', 'Levers', 'Methods', 'Primary_area'] + A_NAMES].copy()
pub = pub.rename(columns={'Region7': 'Region', 'Primary_area': 'Primary_action_area'})
pub.to_csv(os.path.join(OUT, 'gsc2027_coded_abstracts_public.csv'), index=False)
