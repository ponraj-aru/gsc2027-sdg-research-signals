# GSC2027 research signals: coded SDG dataset

Data and code supporting the Perspective *Rethinking the sustainable development agenda beyond 2030*
(GSC2027 Organizing Committee, University of Groningen).

The dataset codes the 735 unique research abstracts submitted to the Global Sustainability
Conference 2027 (GSC2027, University of Groningen, April 2027) by 1 November 2026 to the 17
Sustainable Development Goals (SDGs), seven action areas, five transformation levers and four
evidence types. It is released by the GSC2027 organizers.

**Privacy.** The release contains no abstract text, titles, author names or affiliations. Each
abstract is represented by its conference identifier, theme, topic, the country of the lead
affiliation and the codes derived from it.

## Contents

| Path | Description |
|---|---|
| `data/gsc2027_coded_abstracts_public.csv` | One row per abstract (n = 735); column dictionary below |
| `data/aggregates/` | Aggregate tables behind the figures: SDG shares by theme, income group, region and action area; distinctive vocabulary by income group; summary statistics (`stats*.json`) |
| `code/` | Coding and analysis scripts (Python 3.9; pandas, SciPy, matplotlib, geopandas, fontTools) |
| `boundaries/` | Natural Earth 1:110m country boundaries (public domain), used for the maps |

## Column dictionary (`gsc2027_coded_abstracts_public.csv`)

| Column | Meaning |
|---|---|
| `ID` | Conference submission identifier |
| `Theme` | Conference theme: 1 lessons from the SDGs beyond 2030; 2 resilience across natural and human systems; 3 climate change and development; 4 health, well-being and societal foundations; 5 AI, big data and digitalization |
| `Topic` | Conference sub-topic code (for example 3.2) |
| `Country` | Country of the lead affiliation (`Unknown` if not stated) |
| `Region` | World region of the lead affiliation |
| `Income` | World Bank income group, fiscal year 2026 (`High income` or `Low & middle income`) |
| `SDGs` | All SDGs coded for the abstract, separated by `;`, highest score first |
| `Primary_SDG` | Highest-scoring SDG |
| `N_SDGs` | Number of SDGs coded |
| `Explicit_SDGs` | SDGs named explicitly by number in the abstract |
| `SDG_general` | 1 if the abstract refers to the SDGs or the 2030 Agenda in general |
| `Mentions_interlinkage` | 1 if the abstract uses the language of synergies, trade-offs, nexus, co-benefits, spillovers or interdependence |
| `Mentions_post2030` | 1 if the abstract refers to the period beyond 2030 |
| `Levers` | GSDR 2023 transformation levers engaged (`;`-separated) |
| `Methods` | Evidence types (`;`-separated) |
| `Primary_action_area` | Action area of the primary SDG |
| Seven action-area columns | 1 if any SDG in that area is coded: Urban & infrastructure (SDGs 9, 11); Food systems & nutrition (2); Human well-being & capabilities (1, 3, 4, 5); Energy decarbonization & climate (7, 13); Sustainable & just economies (8, 10, 12); Environmental commons (6, 14, 15); Governance & partnerships (16, 17) |

## Method in brief

Each abstract was coded with a weighted multi-label keyword dictionary (`code/sdg_coding.py`).
Matches in the title or keywords count twice those in the abstract body, phrases count 1.5 times,
ambiguous terms half; explicit numbered SDG references add 3. A goal is assigned when its score
is at least 2 and at least 40% of the abstract's highest goal score. Six duplicate submissions
were removed. In a random validation sample of 30 abstracts, the primary SDG was judged
appropriate in 25 (83%). Full details are in the Supplementary Information of the article.

The scripts read the confidential conference export, which is not part of this release; they are
provided to document exactly how the codes and aggregates were produced.

## Licence

Data (`data/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code (`code/`): MIT
(see `LICENSE`). Country boundaries: Natural Earth, public domain.

## Citation

GSC2027 Organizing Committee (2026). *GSC2027 research signals: coded SDG dataset*.
University of Groningen. https://github.com/ponraj-aru/gsc2027-sdg-research-signals
