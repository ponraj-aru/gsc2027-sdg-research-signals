"""Register Google Sans for matplotlib.

Google Sans ships as a variable font, which matplotlib renders only at its default (Regular) weight.
This module cuts static Regular / Medium / Bold instances (and italics) from the installed variable
font into ./fonts/ (git-ignored) and registers them, so figures can use real bold text.
Import it before creating any figure:  import fontsetup  (sets FAMILY = 'Google Sans')
"""
import os, glob
import matplotlib.font_manager as fm
import matplotlib as mpl

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, 'fonts')
FAMILY = 'Google Sans'
SEARCH = [os.path.expanduser('~/Library/Fonts'), '/Library/Fonts', '/usr/share/fonts', os.path.expanduser('~/.fonts')]
WEIGHTS = {'Regular': 400, 'Medium': 500, 'Bold': 700}


def _find(pattern):
    for d in SEARCH:
        hits = glob.glob(os.path.join(d, '**', pattern), recursive=True)
        if hits:
            return hits[0]
    return None


def _instance(src, style, wght, italic):
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    name = f"GoogleSans-{style}{'Italic' if italic else ''}.ttf"
    dst = os.path.join(OUTDIR, name)
    if os.path.exists(dst):
        return dst
    font = instancer.instantiateVariableFont(TTFont(src), {'wght': wght, 'opsz': 18, 'GRAD': 0})
    sub = (style if style != 'Regular' else '') + (' Italic' if italic else '')
    sub = sub.strip() or 'Regular'
    for rec in font['name'].names:
        if rec.nameID in (1, 16):
            rec.string = FAMILY
        elif rec.nameID in (2, 17):
            rec.string = sub
        elif rec.nameID == 4:
            rec.string = f'{FAMILY} {sub}'
        elif rec.nameID == 6:
            rec.string = f"GoogleSans-{sub.replace(' ', '')}"
    font['OS/2'].usWeightClass = wght
    font['head'].macStyle = (1 if wght >= 700 else 0) | (2 if italic else 0)
    os.makedirs(OUTDIR, exist_ok=True)
    font.save(dst)
    return dst


def setup():
    upright = _find('GoogleSans[[]*.ttf') or _find('GoogleSans-Regular.ttf')
    italic = _find('GoogleSans-Italic[[]*.ttf')
    if upright is None:
        raise FileNotFoundError('Google Sans is not installed; install it from fonts.google.com')
    paths = []
    if '[' in os.path.basename(upright):       # variable font: cut static instances
        for style, w in WEIGHTS.items():
            paths.append(_instance(upright, style, w, False))
            if italic:
                paths.append(_instance(italic, style, w, True))
    else:
        paths.append(upright)
    for p in paths:
        fm.fontManager.addfont(p)
    if len(paths) > 1:  # prefer the static instances over the variable originals
        fm.fontManager.ttflist = [f for f in fm.fontManager.ttflist
                                  if not (f.name == FAMILY and '[' in os.path.basename(f.fname))]
        fm.fontManager._findfont_cached.cache_clear() if hasattr(fm.fontManager, '_findfont_cached') else None
        fm._get_font.cache_clear() if hasattr(fm, '_get_font') else None
    mpl.rcParams['font.family'] = 'sans-serif'
    mpl.rcParams['font.sans-serif'] = [FAMILY, 'Arial', 'DejaVu Sans']
    return paths


setup()
