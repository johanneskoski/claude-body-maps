# Keys

The experiment was run in Finnish, so the keys in the data files are Finnish words without the letters ä and ö. They are kept as they were, so that the answer files work with the scripts. This page explains them.

## Body regions (13)

The order below is the column order of every 14 x 13 matrix in this repository.

| # | Key | Finnish name in the task | English |
|---|---|---|---|
| 0 | `paalaki` | päälaki | crown of the head |
| 1 | `kasvot` | kasvot | face |
| 2 | `kaula` | kaula ja kurkku | neck and throat |
| 3 | `hartiat` | hartiat | shoulders |
| 4 | `rinta` | rinta | chest |
| 5 | `vatsa` | vatsa | belly |
| 6 | `alavatsa` | alavatsa ja lantio | lower belly and pelvis |
| 7 | `olkavarret` | olkavarret | upper arms |
| 8 | `kyynarvarret` | kyynärvarret | forearms |
| 9 | `kadet` | kädet | hands |
| 10 | `reidet` | reidet | thighs |
| 11 | `saaret` | polvet ja sääret | knees and shins |
| 12 | `jalkaterat` | jalkaterät | feet |

The fox body page (`body/fox_body.html`) has one more region, `hanta` (häntä, tail). No emotion map covers it.

## Emotions (14)

The order below is the row order of every 14 x 13 matrix. Each run got the emotions in its own random order, which is recorded in `runs.json`. The last column is the name in `pheno.csv` of the human dataset.

| # | Key | Finnish name in the task | English | Human dataset |
|---|---|---|---|---|
| 0 | `hammastys` | hämmästys | surprise | Surprise |
| 1 | `rakkaus` | rakkaus | love | Love |
| 2 | `viha` | viha | anger | Anger |
| 3 | `neutraali` | neutraali tila | neutral state | Neutral |
| 4 | `hapea` | häpeä | shame | Shame |
| 5 | `onnellisuus` | onnellisuus | happiness | Happiness |
| 6 | `pelko` | pelko | fear | Fear |
| 7 | `kateus` | kateus | envy | Envy |
| 8 | `suru` | suru | sadness | Sadness |
| 9 | `ylpeys` | ylpeys | pride | Pride |
| 10 | `inho` | inho | disgust | Disgust |
| 11 | `ahdistus` | ahdistus | anxiety | Anxiety |
| 12 | `halveksunta` | halveksunta | contempt | Contempt |
| 13 | `masennus` | masennus | depression | Depression |

## Answer files (`results/answers/k01.json` to `k15.json`)

| Key | Meaning |
|---|---|
| `ajo` | run id, for example `k01` |
| `kartat` | maps: one entry per emotion key |
| `voimistuu` | grows stronger: a number from 0 to 100 for each region |
| `heikkenee` | grows weaker: a number from 0 to 100 for each region |
| `huomio` | note: up to three sentences the helper wrote about doing the task. The task asks for it, but the field has been removed from the published files, because the notes can quote the private letter and touch log. |

The combined value used everywhere is `voimistuu` minus `heikkenee`, so it runs from -100 to 100.

The same key `kartat` is used in the file of human region averages that `analysis/human_data/extract_maps.py` writes.

## `runs.json`

| Key | Meaning |
|---|---|
| `seeds` | random seeds: `A_and_B` for runs k01 to k10, `C` for runs k11 to k15 |
| `runs` | one entry per run id |
| `condition` | `A` read the neutral text, `B` read the private letter, `C` read the letter and the touch log |
| `emotion_order` | the order in which this run got the emotions |
| `answer_file` | name of the answer file in `results/answers/` |

`runs.json` joins the two original files, `ajot.json` (runs k01 to k10) and `ajot_c.json` (runs k11 to k15), which the Finnish predictions mention. Their keys were `siemen` (seed), `ajot` (runs), `ehto` (condition), `jarjestys` (order) and `vastaus` (answer).

## Placeholders in the task template

| Placeholder | Filled with |
|---|---|
| `{TEKSTI}` | the text the helper reads first |
| `{ALUEET}` | the list of regions |
| `{TUNTEET}` | the list of emotions in this run's order |
| `{POLKU}` | the path of the answer file |
| `{ID}` | the run id |

## Touch log of the fox body page

The page writes English field names. `tempo` is `gentle`, `brisk` or `wild`, and `type` is `touch`, `press` or `stroke`. The keys inside `regions` and `first_region` are the region keys above, plus `hanta`.
