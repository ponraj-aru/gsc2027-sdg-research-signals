"""Generate LaTeX tables for the Supplementary Information from the code and outputs."""
import os, pandas as pd
from sdg_coding import SDG_TERMS, SDG_NAMES, LEVERS, SPECIAL_WEAK

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'tables'); os.makedirs(T, exist_ok=True)
esc = lambda s: s.replace('&', r'\&').replace('_', r'\_').replace('%', r'\%').replace('*', r'$^{*}$')

with open(os.path.join(T, 'si_dictionary.tex'), 'w') as f:
    for g in range(1, 18):
        terms = ', '.join(esc(t) + ('$^{w}$' if t in SPECIAL_WEAK else '') for t in SDG_TERMS[g])
        f.write(f'{g} & {esc(SDG_NAMES[g])} & {terms} \\\\\n')
with open(os.path.join(T, 'si_levers.tex'), 'w') as f:
    for k, v in LEVERS.items():
        f.write(f'{esc(k)} & {", ".join(esc(t) for t in v)} \\\\\n')

r = pd.read_csv(os.path.join(HERE, 'outputs', 'region_by_theme.csv'))
with open(os.path.join(T, 'si_region.tex'), 'w') as f:
    for _, x in r.iterrows():
        row = [str(x['Region']).replace('All', r'\textbf{Total}').replace('&', r'\&')] + [str(int(x[c])) for c in ['1', '2', '3', '4', '5', 'All']]
        f.write(' & '.join(row) + ' \\\\\n')

i = pd.read_csv(os.path.join(HERE, 'outputs', 'income_comparison.csv')).sort_values('SDG')
with open(os.path.join(T, 'si_income.tex'), 'w') as f:
    for _, x in i.iterrows():
        g = int(x.SDG)
        f.write(f'{g} & {esc(SDG_NAMES[g])} & {x.HI:.1f} & {x.LMI:.1f} & {x.p:.3f} & {x.q:.3f} \\\\\n')
print('ok')

# Splice tables into the SI (avoids \input-inside-tabular issues)
import re
tpl = open(os.path.join(HERE, 'supplementary_template.tex')).read()
out = re.sub(r'%%INPUT:(tables/[a-z_]+\.tex)%%', lambda m: open(os.path.join(HERE, m.group(1))).read().rstrip('\n'), tpl)
open(os.path.join(HERE, 'supplementary.tex'), 'w').write(out)
print('supplementary.tex written')
