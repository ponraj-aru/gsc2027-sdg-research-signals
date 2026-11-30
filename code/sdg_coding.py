"""
Multi-label SDG coding of GSC2027 abstracts (source: adminPapersBrowse_2026-11-01_04-41-18.doc,
parsed into GSC2027_Abstract_Submissions_Master.csv, n = 741).

Method (reported in the manuscript Methods):
  * A curated keyword dictionary per SDG (adapted from the logic of published SDG-mapping
    query sets, e.g. Aurora / Elsevier / SIRIS) is matched with word-boundary regexes.
  * Hits in Title or author Keywords weigh 2, hits in Abstract weigh 1 (each distinct term
    counted once per field). Explicit "SDG n" / "Goal n" mentions weigh 3.
  * An abstract is assigned an SDG if its score >= THRESHOLD. The primary SDG is the
    highest-scoring one. Abstracts with no SDG reaching the threshold are coded
    "SDG-general" if they talk about the SDGs/2030 Agenda as a whole.
  * Transformation levers follow the Global Sustainable Development Report 2023 (GSDR):
    governance, economy & finance, science & technology, individual & collective action,
    capacity building.
Outputs: coded_abstracts.csv and summary tables in ./outputs/
"""
import csv, re, os, json, collections, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'GSC2027_Abstract_Submissions_Master.csv')
OUT = os.path.join(HERE, 'outputs'); os.makedirs(OUT, exist_ok=True)
THRESHOLD = 2.0
# Second copies of exact / near-duplicate submissions (from GSC2027_Duplicate_Submissions_Audit.xlsx)
EXCLUDE = {'285','412','456','731','801','204'}
REL = 0.4   # secondary SDGs must reach REL x the top score

SDG_NAMES = {
 1:'No poverty',2:'Zero hunger',3:'Good health & well-being',4:'Quality education',5:'Gender equality',
 6:'Clean water & sanitation',7:'Affordable & clean energy',8:'Decent work & economic growth',
 9:'Industry, innovation & infrastructure',10:'Reduced inequalities',11:'Sustainable cities & communities',
 12:'Responsible consumption & production',13:'Climate action',14:'Life below water',15:'Life on land',
 16:'Peace, justice & strong institutions',17:'Partnerships for the goals'}

# Stems are allowed with a trailing \w* (written as 'stem*').
SDG_TERMS = {
 1: ['poverty','poor households','the poor','extreme poverty','social protection','cash transfer*','livelihood*',
     'informal settlement*','slum*','vulnerable households','basic services','microfinance','deprivation','destitut*'],
 2: ['hunger','food security','food insecurity','food system*','agricultur*','farmer*','farming','crop*','malnutrition',
     'undernutrition','nutrition*','smallholder*','agroecolog*','agri-food','agrifood','food production','irrigat*',
     'livestock','fisher* livelihood*','yield*','food sovereignty','seed*','paddy','rice','maize','wheat','famine'],
 3: ['health*','well-being','wellbeing','disease*','mortality','mental health','healthcare','health care','hospital*',
     'pandemic','covid*','epidemic*','malaria','tuberculosis','hiv','air pollution','non-communicable','ncd*','maternal',
     'child mortality','vaccin*','one health','planetary health','obesity','diet-related','heat stress','heat-related',
     'medical','patient*','clinical','universal health coverage','psychological','life expectancy'],
 4: ['education*','school*','student*','teacher*','curricul*','universit*','higher education','literacy',
     'pedagog*','esd','education for sustainable development','skills','capacity building','classroom*',
     'lifelong learning','teaching','learners','educational'],
 5: ['gender*','women','woman','girl*','female*','feminis*','empowerment of women','women\'s empowerment',
     'gender-based violence','gender equality','maternal','men and women','intersectional*'],
 6: ['water','sanitation','wash','drinking water','groundwater','wastewater','water scarcity','water quality',
     'water resource*','watershed*','river*','hydrolog*','drought*','flood*','aquifer*','water management',
     'freshwater','wetland*','catchment*','basin*'],
 7: ['energy','renewable*','solar','wind power','wind energy','photovoltaic*','electricit*','energy access',
     'energy transition','energy efficien*','clean cooking','biofuel*','bioenergy','hydrogen','power grid*',
     'decarboni*','fossil fuel*','coal','geotherm*','battery','batteries','energy poverty','off-grid','mini-grid*'],
 8: ['employment','job*','labour','labor','decent work','economic growth','gdp','informal economy','informal sector',
     'income*','wage*','entrepreneur*','sme*','tourism','productivity','unemployment','workers','livelihood*',
     'green jobs','beyond gdp','degrowth','post-growth','economy','economic'],
 9: ['innovation*','infrastructure*','industr*','technolog*','manufactur*','research and development','r&d','digital*',
     'artificial intelligence','ai','machine learning','big data','internet','ict','broadband','start-up*','startup*',
     'remote sensing','satellite*','blockchain','internet of things','iot','deep learning','algorithm*'],
 10: ['inequalit*','inequit*','equity','equitable','marginali*','exclusion','inclusion','inclusive','migra*',
     'refugee*','disabilit*','indigenous','minorit*','discriminat*','vulnerable group*','justice','just transition',
     'global south','north-south','redistribut*','social justice','environmental justice','climate justice'],
 11: ['urban*','city','cities','municipal*','housing','transport*','mobility','public transport','green space*','resilient cities',
     'smart cit*','metropolitan','neighbourhood*','neighborhood*','local government*','spatial planning','built environment',
     'cultural heritage','disaster risk','peri-urban','settlement*','walkab*','cycling','buildings'],
 12: ['circular economy','circularity','consumption','waste','recycl*','sustainable production','supply chain*',
     'life cycle','lca','plastic*','food waste','resource efficien*','material footprint','sustainable procurement',
     'corporate sustainability','esg','sustainability report*','eco-label*','consumer*','bioeconomy','bio-based',
     'reuse','remanufactur*','extended producer'],
 13: ['climate','climate change','global warming','greenhouse gas*','ghg','carbon','co2','emission*','net-zero',
     'net zero','mitigation','adaptation','paris agreement','unfccc','cop2*','cop3*','climate finance','loss and damage',
     'climate resilience','extreme weather','heatwave*','sea-level','sea level','low-carbon','carbon neutral*',
     'climate risk*','climate policy'],
 14: ['ocean*','marine','sea','seas','coastal','coral*','fisheries','fishery','fish stock*','blue economy','mangrove*',
     'seascape*','maritime','aquaculture','offshore','marine protected','seagrass','estuar*','plastic pollution'],
 15: ['biodiversity','ecosystem*','forest*','deforestation','land use','land-use','land degradation','desertification',
     'soil*','species','habitat*','conservation','protected area*','nature-based solution*','nbs','restoration',
     'rewilding','landscape*','pollinat*','wildlife','nature\'s contribution*','natural capital','agroforestry',
     'reforestation','afforestation','peatland*','grassland*','mountain*'],
 16: ['governance','institution*','policy*','policies','corruption','accountability','transparen*','rule of law',
     'conflict*','peace*','violence','security','democra*','participat*','legal','law*','regulat*','justice system',
     'human rights','public administration','decision-making','political','government*','legitimacy','trust'],
 17: ['partnership*','multi-stakeholder','stakeholder*','international cooperation','development cooperation',
     'official development assistance','oda','finance','financing','funding','debt','trade','technology transfer',
     'capacity-building','data availability','statistical capacity','monitoring','indicator*','voluntary national review*',
     'vnr*','localization','localisation','policy coherence','global partnership','south-south','triangular cooperation',
     'collaborat*','co-creation','transdisciplinar*'],
}

SPECIAL_WEAK = {'ai','sea','seas','city','cities','security','policy*','policies','trade','skills','economy','economic','finance','monitoring','indicator*','collaborat*','stakeholder*',
                'law*','legal','trust','political','technolog*','digital*','consumer*','income*','yield*','seed*',
                'species','crop*','buildings','settlement*','government*','institution*','participat*','inclusion',
                'inclusive','equity','equitable','justice','industr*','innovation*','esd','nbs','wash','oda','ghg'}
# SPECIAL_WEAK terms are ambiguous across goals get weight 0.5.

def compile_terms(terms):
    out = []
    for t in terms:
        stem = t.endswith('*')
        parts = re.split(r'([ \-])', t.rstrip('*'))
        core = ''.join(r'[\s\-]+' if p == ' ' else r'[\s\-]?' if p == '-' else re.escape(p) for p in parts)
        pat = r'\b' + core + (r'\w*' if stem else r'\b')
        out.append((t, re.compile(pat, re.I)))
    return out

COMPILED = {g: compile_terms(ts) for g, ts in SDG_TERMS.items()}
# 'ai' must be uppercase-ish standalone to avoid matching names; handle case-sensitively
AI_RE = re.compile(r'\bAI\b')

def term_weight(t):
    if t in SPECIAL_WEAK: return 0.5
    if ' ' in t or '-' in t: return 1.5
    return 1.0

EXPLICIT = re.compile(r'\b(?:SDGs?|Goal|Sustainable Development Goal)\s*#?\s*(\d{1,2})\b', re.I)
EXPLICIT_LIST = re.compile(r'\bSDGs?\s*((?:\d{1,2}\s*(?:,|and|&|\+|/)\s*)+\d{1,2})', re.I)
SDG_GENERAL = re.compile(r'\b(SDGs?|Sustainable Development Goals?|2030 Agenda|Agenda 2030|post-2030|beyond 2030)\b', re.I)

LEVERS = {
 'Governance': ['governance','institution*','policy*','policies','regulat*','law*','government*','policy coherence',
                'accountability','decision-making','multi-level','polycentric'],
 'Economy & finance': ['finance','financing','investment*','economic','economy','market*','tax*','subsid*','price*',
                       'budget*','fiscal','business*','compan*','corporate','green bond*','insurance'],
 'Science & technology': ['technolog*','innovation*','digital*','artificial intelligence','machine learning','model*',
                          'remote sensing','big data','data-driven','simulation*','sensor*','platform*','algorithm*'],
 'Individual & collective action': ['community','communities','behaviour*','behavior*','citizen*','grassroots',
                                    'social movement*','co-creation','participat*','household*','youth','civil society',
                                    'local knowledge','indigenous knowledge','lifestyle*','norms','values','inner development'],
 'Capacity building': ['capacity building','capacity-building','education*','training','skills','lifelong learning',
                       'knowledge transfer','literacy','curricul*','higher education','universit*'],
}
LEVERS_C = {k: compile_terms(v) for k, v in LEVERS.items()}

METHOD_TYPES = {
 'Modelling / quantitative': r'\b(model(?:l)?ing|regression|panel data|econometric|simulation|scenario[s]?|machine learning|index|indices|spatial analysis|GIS|remote sensing|survey of \d+|structural equation|quantitative)\b',
 'Qualitative / case study': r'\b(case stud(?:y|ies)|interview[s]?|focus group[s]?|ethnograph\w*|qualitative|thematic analysis|participatory|fieldwork|document analysis)\b',
 'Review / synthesis': r'\b(systematic review|literature review|scoping review|meta-analysis|bibliometric|review of)\b',
 'Conceptual / policy analysis': r'\b(framework|conceptual|policy analysis|discourse|we argue|this paper argues|theoretical)\b',
}

TRADEOFF = re.compile(r'\b(trade-?offs?|synerg\w+|interlinkage\w*|interaction\w*|nexus|co-benefit\w*|spill-?over\w*|interdependen\w+)\b', re.I)
POST2030 = re.compile(r'\b(post-?2030|beyond 2030|after 2030|2030 and beyond|future agenda|next agenda)\b', re.I)

HIGH_INCOME = {'Australia','Austria','Belgium','Bulgaria','Canada','Cyprus','Czech Republic','Denmark','Estonia',
 'Finland','France','Germany','Greece','Hungary','Ireland','Israel','Italy','Japan','Kuwait','Netherlands',
 'New Zealand','Oman','Poland','Portugal','Romania','Saudi Arabia','Singapore','Slovakia','South Korea','Spain',
 'Sweden','Switzerland','Taiwan','United Arab Emirates','United Kingdom','United States','Uruguay'}
REGION = {
 'Europe':['Austria','Belgium','Bulgaria','Cyprus','Czech Republic','Denmark','Estonia','Finland','France','Germany',
           'Greece','Hungary','Ireland','Italy','Moldova','Netherlands','Poland','Portugal','Romania','Slovakia','Spain',
           'Sweden','Switzerland','United Kingdom'],
 'Sub-Saharan Africa':['Benin','Burkina Faso','Cameroon','DR Congo','Ethiopia','Ghana','Kenya','Malawi','Mozambique',
           'Nigeria','South Africa','Tanzania','The Gambia','Uganda','Zimbabwe','Sudan'],
 'Middle East & North Africa':['Egypt','Iran','Israel','Kuwait','Lebanon','Morocco','Oman','Saudi Arabia','Turkey',
           'United Arab Emirates','Yemen','Azerbaijan'],
 'South Asia':['Afghanistan','Bangladesh','India','Nepal','Pakistan','Sri Lanka'],
 'East Asia & Pacific':['Australia','China','Indonesia','Japan','Malaysia','New Zealand','Philippines','Singapore',
           'South Korea','Taiwan','Thailand','Vietnam'],
 'Americas':['Argentina','Brazil','Canada','Ecuador','Mexico','United States','Uruguay','Venezuela'],
}
C2R = {c: r for r, cs in REGION.items() for c in cs}

def score_text(text, weight, scores, hits, compiled):
    for g, terms in compiled.items():
        for t, rx in terms:
            if t == 'ai':
                m = AI_RE.search(text)
            else:
                m = rx.search(text)
            if m:
                key = (g, t)
                if key in hits: continue   # each term counted once across fields (max weight kept)
                hits.add(key)
                scores[g] += weight * term_weight(t)

def code_row(r):
    title, kw, ab = r['Title'], r['Keywords'], r['Abstract_Text']
    scores = collections.Counter(); hits = set()
    score_text(title + ' . ' + kw, 2.0, scores, hits, COMPILED)
    score_text(ab, 1.0, scores, hits, COMPILED)
    full = ' '.join([title, kw, ab])
    explicit = set()
    for m in EXPLICIT.finditer(full):
        n = int(m.group(1))
        if 1 <= n <= 17: explicit.add(n)
    for m in EXPLICIT_LIST.finditer(full):
        for n in re.findall(r'\d{1,2}', m.group(1)):
            if 1 <= int(n) <= 17: explicit.add(int(n))
    for n in explicit: scores[n] += 3
    top = max(scores.values()) if scores else 0
    sdgs = sorted([g for g, s in scores.items() if s >= THRESHOLD and s >= REL * top], key=lambda g: -scores[g])
    lev = collections.Counter(); lh = set()
    score_text(full, 1.0, lev, lh, LEVERS_C)
    levers = [k for k, v in lev.items() if v >= 2]
    methods = [k for k, rx in METHOD_TYPES.items() if re.search(rx, full, re.I)]
    country = r['Primary_Country']
    return {
        'ID': r['ID'], 'Theme': r['Theme_Number'], 'Topic': r['Topic_Code'], 'Country': country,
        'Region': C2R.get(country, 'Unknown'),
        'Income': 'Unknown' if country == 'Unknown' else ('High income' if country in HIGH_INCOME else 'Low & middle income'),
        'SDGs': ';'.join(map(str, sdgs)), 'Primary_SDG': sdgs[0] if sdgs else '',
        'N_SDGs': len(sdgs), 'Explicit_SDGs': ';'.join(map(str, sorted(explicit))),
        'SDG_general': int(bool(SDG_GENERAL.search(full))),
        'Mentions_interlinkage': int(bool(TRADEOFF.search(full))),
        'Mentions_post2030': int(bool(POST2030.search(full))),
        'Levers': ';'.join(sorted(levers)), 'Methods': ';'.join(methods),
        'Scores': json.dumps({g: round(s, 1) for g, s in sorted(scores.items())}),
        'Title': title,
    }

def main():
    csv.field_size_limit(10**9)
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    rows = [r for r in rows if r['ID'] not in EXCLUDE]
    coded = [code_row(r) for r in rows]
    with open(os.path.join(OUT, 'coded_abstracts.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(coded[0].keys())); w.writeheader(); w.writerows(coded)
    n = len(coded)
    c = collections.Counter(int(s) for x in coded for s in x['SDGs'].split(';') if s)
    p = collections.Counter(x['Primary_SDG'] for x in coded if x['Primary_SDG'] != '')
    print(f'n={n}; uncoded={sum(1 for x in coded if not x["SDGs"])}; mean SDGs/abstract='
          f'{sum(x["N_SDGs"] for x in coded)/n:.2f}')
    for g in range(1, 18):
        print(f'SDG{g:>2} {SDG_NAMES[g]:<40} any={c[g]:>4} ({100*c[g]/n:4.1f}%)  primary={p[g]:>3}')

if __name__ == '__main__':
    main()
