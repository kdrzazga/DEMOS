# Wars since 1945 - design

A memorial demo about the deadliest wars after WW2. A dark globe, a year counter running from 1945
to today, and one pile of particles that never resets.

Status: the globe, year counter, 28 war lights, falling particles, pile and lecture playback are coded (`python main.py wars w`).
The full scenes of China and Indochina are coded too. The other scenes and the music are not. Items marked **(proposal)** are not decided.

Windowed shortcuts: RIGHT and LEFT jump between wars, END jumps to the final pile.

## Rules

- **Deadliest wars only.** A war is in if a credible estimate puts it above about 300,000 deaths.
- **Hunger and disease count.** The toll is war deaths of every kind, not only combat.
- **Ranges, never one number.** The screen shows "0.5-3M", and marks tolls that are mostly hunger and disease.
- **Chronological, not a countdown.** Many ranges overlap, and a ranking would turn the dead into a contest.
- **Memorial tone.** No heroic weapon shots, no winners and losers, no gore, quiet music.

## Main image

- One particle is 1,000 dead, the same scale for every war.
- Each war lights up at its place on the globe, and its particles fall onto one common pile.
- **(proposal)** Bright particles stand for the low estimate, faint ones for the gap up to the high estimate.
  The uncertainty is then visible without any text.
- Sum of the ranges below: about 18.5M low, 47.5M high, so about 18,500 bright and 29,000 faint particles.
- The last shot is the whole pile.

## The 28 wars, in running order

Deaths in millions. "Scene" means a full scene; the others light up on the globe only.
Support: **good**, **fair**, **disputed** (serious estimates far apart), **weak** (thin sourcing),
**open** (toll still changing). Sources are in the last section, by number.

| # | War | Years shown | Low | High | Support | Lat, lon | Shown as |
|---|---|---|---|---|---|---|---|
| 1 | Chinese Civil War | 1945-49 | 2.5 | 6.0 | weak | 35, 110 | Scene |
| 2 | Indochina | 1946-54 | 0.3 | 0.8 | fair | 21, 105 | Scene |
| 3 | Korea | 1950-53 | 1.5 | 4.5 | fair | 38, 127 | Scene |
| 4 | Algeria | 1954-62 | 0.3 | 1.5 | disputed | 36, 4 | Globe |
| 5 | Vietnam | 1955-75 | 0.8 | 3.4 | good | 16, 107 | Scene |
| 6 | Sudan, first war | 1955-72 | 0.5 | 1.0 | weak | 6, 31 | Globe |
| 7 | Nigeria / Biafra | 1967-70 | 0.5 | 3.0 | disputed | 6, 7 | Scene |
| 8 | Cambodia | 1970-79 | 1.8 | 2.5 | good | 12, 105 | Scene |
| 9 | Bangladesh | 1971 | 0.27 | 3.0 | disputed | 24, 90 | Scene |
| 10 | Ethiopia | 1974-91 | 0.8 | 1.8 | fair | 12, 39 | Scene |
| 11 | Angola | 1975-2002 | 0.5 | 0.8 | fair | -12, 17 | Globe |
| 12 | Mozambique | 1977-92 | 0.6 | 1.0 | fair | -18, 35 | Globe |
| 13 | Afghanistan-USSR | 1979-89 | 0.6 | 2.0 | fair | 34, 66 | Scene |
| 14 | Iran-Iraq | 1980-88 | 0.35 | 1.25 | disputed | 31, 48 | Globe |
| 15 | Sudan, second war | 1983-2005 | 1.9 | 2.0 | weak | 8, 30 | Scene |
| 16 | Colombia | 1985-2018 | 0.45 | 0.45 | good | 4, -74 | Globe |
| 17 | Rwanda | 1990-94 | 0.5 | 0.8 | good | -2, 30 | Globe |
| 18 | Somalia | 1991- | 0.35 | 1.0 | fair | 3, 45 | Globe |
| 19 | Second Congo War | 1998-2003 | 1.0 | 5.4 | disputed | -2, 27 | Scene |
| 20 | Afghanistan | 2001-21 | 0.18 | 0.54 | fair | 32, 65 | Globe |
| 21 | Iraq | 2003-11 | 0.05 | 0.75 | fair, best 0.46 | 33, 44 | Globe |
| 22 | Sudan, Darfur and the war from 2023 | 2003- | 0.45 | 0.7 | open | 14, 27 | Globe |
| 23 | Boko Haram, Nigeria | 2009- | 0.35 | 0.35 | fair, modelled | 12, 13 | Globe |
| 24 | Syria | 2011-24 | 0.53 | 0.66 | good | 35, 38 | Globe |
| 25 | South Sudan | 2013-18 | 0.38 | 0.38 | good | 7, 31 | Globe |
| 26 | Ukraine | 2014- | 0.6 | 0.9 | open | 48, 37 | Scene |
| 27 | Yemen | 2014- | 0.38 | 0.38 | fair, modelled, to end of 2021 | 15, 44 | Globe |
| 28 | Tigray | 2020-22 | 0.1 | 0.6 | disputed | 14, 39 | Globe |

Mostly hunger and disease: Biafra, Ethiopia, Mozambique, second Sudan war, Somalia, Congo, Darfur,
Boko Haram, Yemen, and the upper part of Afghanistan 2001-21.

Our own sums, not published totals: Cambodia (civil war + Khmer Rouge), Ethiopia (combat and terror + famine),
Afghanistan 2001-21 (direct + indirect), Sudan from 2003 (Darfur + current war), Ukraine (both armies + civilians).

## Full scenes (proposal)

One motif each, always ending with the particles falling back to the globe.

| War | Motif |
|---|---|
| China (coded) | Mao and Chiang as 3D busts, then the siege of Changchun on a map and in a photograph |
| Indochina (coded) | Ho Chi Minh as a 3D bust, Dien Bien Phu on a map and in two photographs, Vietnam splitting in two |
| Korea | A frozen ridge at night, a column of refugees crossing a river |
| Vietnam | Jungle canopy from above, rotor sound only, the green burning away |
| Biafra | A night airstrip, one relief plane, a queue of empty bowls |
| Cambodia | An emptied city, then rice fields with rows of sandals |
| Bangladesh | A river delta in the monsoon, an endless refugee road |
| Ethiopia | Cracked earth, a feeding camp at dawn |
| Afghanistan-USSR | A mountain valley, an abandoned village, toys on a path |
| Sudan, second war | A line of children walking across the savannah |
| Congo | Rainforest and river, a mine, mist covering the villages |
| Ukraine | A sunflower field turning into trenches, lit windows failing in a tower block |

## China scene

`china_scene.py`, times in seconds from the start of the recording. A new recording needs new times there.

| From | Spoken | Shown |
|---|---|---|
| 0 | Japan surrendered | The camera dives to China |
| 5.5 | The war flares up again | Chiang Kai-shek, then Mao Zedong, both swaying a little |
| 11 | The Nationalists and the Communists | They turn to face each other, head first |
| 17.3 | Changchun is surrounded | Map, a ring closing around the city |
| 22.7 | The civilians starve | Photograph of the siege |
| 27.5 | The Communists win | Still face to face, then Chiang turns away and withdraws into the dark |
| 31.6 | Nobody counted the dead | Back to the globe and the falling particles |

- The year, name and toll are hidden during the scene, because the counter still says 1945.
- The particles go on falling during the scene, but are only seen before and after it.
- The movements are the `Pose` lists in `china_scene.py`: start, seconds, body turn, head turn, lean, step.
  Angles and steps count towards the middle of the screen, so negative ones point away from the rival.
- Busts: sculpted by `blender/build_statues.py` after the two portraits, exported by `blender/export_statues.py`
  to `models/*.npz`. The portraits themselves are not used in the models.

## Indochina scene

`indochina_scene.py`, times in seconds from the start of the recording.

| From | Spoken | Shown |
|---|---|---|
| 0 | France wanted its colony back | The camera dives to Indochina |
| 3.5 | The Viet Minh, led by Ho Chi Minh | Ho Chi Minh, slowly turning |
| 12.1 | The French held the cities | Map of the north |
| 18.5 | Surrounded at Dien Bien Phu | A ring closes around the valley |
| 20.4 | Beaten | Photograph: French soldiers surrender |
| 23.0 | France left | Photograph: the flag on the bunker |
| 24.7 | Split into North and South | Outline of Vietnam parting at the 17th parallel |
| 29.0 | | Back to the globe |

- `war_scene.py` is the base of both scenes: dive, darkness, busts with names, titles.
- The outline of Vietnam in `divided_vietnam.py` is simplified and drawn from general knowledge.
- The model has glasses as a separate part. They are hidden: remove `("glasses",)` in `indochina_scene.py` to show them.

## Lectures

Each war stays on screen for as long as its recording lasts, and its particles fall the whole time.

- Texts: `resources/wars.txt`, one block per war, title line first.
- Recordings: `resources/lectures/`, mp3, ogg, wav or flac. The file name starts with the war's number in the table
  above, so `01.mp3` and `01 Chinese Civil War.mp3` both work.
- A war with a full scene keeps its recording next to its pictures, in the folder named in `war_records.py`.
- A war without a recording stays silent and gets its length from the text, at 150 words per minute.

## Running order (proposal)

1. Black screen, "1945", the globe fades in.
2. The year counter runs. Each war lights up when the globe reaches it, and its lecture is read.
3. At a full-scene war the counter stops, the camera dives to the place, the scene plays, and we return.
4. The counter reaches today. Wars still going on keep glowing.
5. The camera turns from the globe to the pile. Silence, then one closing line of text.

Estimated length: about 17.5 minutes, set by the recordings.

## What the repo already has

- `lib/space/historical_earth.py` - globe with political maps, `show_year()` crossfade, named places.
- `lib/demo_phases.py` - `DemoPhase`, `PhaseStepSequencer`, `Camera`, `GeoPoint` for the scene sequence.
- `lib/pygame_demo.py` - window, main loop, synchronized music start.
- `lib/caption_sequence.py`, `lib/particles.py`, `lib/music_fade_out.py`.

Solved for this demo only, without touching the shared map: `dark_globe.py` recolours all land to one dark tone,
keeps faint borders, and turns the Caspian and Azov seas back into water. South Sudan's border is still missing.

The particle scale is one setting, `deaths_per_particle` in `main.py`; the legend text in `captions.py` must match it.

## Not in the list

- **Below the line:** Bosnia, Greece, Gulf 1990-91, Arab-Israeli wars, Liberia, Sierra Leone, Ivory Coast,
  Guinea-Bissau, Mali, Chechnya/Dagestan. Dropped on approximate figures that were not source-checked.
- **Burundi 1993-2005:** 0.15-0.3M, reaches the line only at the very top.
- **Uganda 1981-86:** up to 0.5M, but only one unsourced upper figure found.

## Open questions

1. Language of the on-screen text: English, Polish or both?
2. Music: one piece for the whole demo, or silence under some scenes?
3. Full scenes: should they play under the lecture of their war? That would add no time.

## Sources

Checked 2 January 2027, mostly through search summaries and reference pages rather than the original studies.
Anything printed on screen should be confirmed in the original first, starting with the weak and open rows.

1. China: https://en.wikipedia.org/wiki/Chinese_Civil_War
2. Indochina: https://indochine.uqam.ca/le-dictionnaire/223-casualties-indochina-war.html (low), https://en.wikipedia.org/wiki/First_Indochina_War (high)
3. Korea: https://sites.tufts.edu/atrocityendings/?p=79 (PRIO range, mid value 3M)
4. Algeria: https://countrystudies.us/algeria/34.htm
5. Vietnam: https://en.wikipedia.org/wiki/Vietnam_War_casualties (low: 1965-75 demographic study; high: 1995 government total)
6. Sudan, first war: https://www.ushmm.org/en/genocide-prevention/countries/sudan/a-country-divided, https://www.ebsco.com/research-starters/history/first-sudanese-civil-war-erupts
7. Biafra: https://www.wikipedia.org/wiki/Biafra_War, https://rd.springer.com/referenceworkentry/10.1007/978-3-319-55387-0_8
8. Cambodia: https://escholarship.org/content/qt0n9512vk/qt0n9512vk.pdf?t=rhmad3 (Khmer Rouge, 1.5-2.25M), https://www.scribd.com/doc/336406/kiernanrevised1 (1970-75, about 0.3M)
9. Bangladesh: https://today.thefinancialexpress.com.bd/print/bangladesh-liberation-war-claimed-269000-lives (low), https://origins.osu.edu/milestones/bangladesh-liberation-war (high)
10. Ethiopia: https://en.wikipedia.org/wiki/Casualties_and_impact_of_the_Ethiopian_Civil_War
11. Angola: https://ucdp.uu.se/additionalinfo/475/1 (0.5M), https://en.wikipedia.org/wiki/List_of_wars_by_death_toll (0.8M)
12. Mozambique: https://sites.tufts.edu/atrocityendings/?p=44
13. Afghanistan-USSR: https://en.wikipedia.org/wiki/Soviet%E2%80%93Afghan_War
14. Iran-Iraq: https://kurzman.unc.edu/death-tolls-of-the-iran-iraq-war (argues the high figures are far too high), https://pmc.ncbi.nlm.nih.gov/articles/PMC5074574 (Iraqi deaths)
15. Sudan, second war: https://sudanreeves.org/2011/07/19/quantifying-genocide-in-sudan-south-sudan-the-nuba-mountains-and-darfur-from-data-available-as-of-august-2010/ (Burr's 1.9M, to 1998)
16. Colombia: https://www.aljazeera.com/news/2022/6/29/colombia-truth-commission-presents-final-report-on-civil-conflict (about 122,000 more disappeared)
17. Rwanda: https://africanarguments.org/?p=15083, https://lirias.kuleuven.be/retrieve/566353 (Tutsi victims of the genocide; the government figure is 1.07M)
18. Somalia: https://www.globalsecurity.org/military/world/war/somalia.htm, https://www.lshtm.ac.uk/newsevents/news/2013/somalia_famine.html
19. Congo: https://www.rescue.org/report/mortality-democratic-republic-congo-ongoing-crisis (5.4M, 1998-2007), https://www.nbcnews.com/id/wbna34958903 (criticism)
20. Afghanistan 2001-21: https://watson.brown.edu/costsofwar/figures/2021/WarDeathToll (176,000 direct), https://wikiwand.com/EN/Civilian_casualties_in_the_war_in_Afghanistan_(2001–2021) (up to 360,000 indirect, 2015 estimate)
21. Iraq: https://journals.plos.org/plosmedicine/article/info:doi/10.1371/journal.pmed.1001533 (461,000; interval 48,000-751,000)
22. Sudan from 2003: https://www.eurekalert.org/pub_releases/2010-01/l-n8o012010.php (Darfur, 298,000), https://www.npr.org/2026/02/15/nx-s1-5715154/6000-killed-during-rsf-attack-sudan-el-fasher-un (current war, 150,000); the 400,000 upper figure is a former US envoy's estimate, seen only second-hand
23. Boko Haram: https://www.aljazeera.com/news/2021/6/24/northeast-nigeria-conflict-killed-more-than-300000-children-un (UNDP, to end of 2020)
24. Syria: https://www.arabnews.com/node/2584975/middle-east (0.53M), https://en.wikipedia.org/wiki/Casualties_of_the_Syrian_civil_war (0.66M)
25. South Sudan: https://lshtm.ac.uk/south-sudan-report-faqs
26. Ukraine: https://www.nbcnewyork.com/news/national-international/russia-soldiers-killed-ukraine-war-estimate-suggests-700000/6576211/ (leaked registry, not authenticated by NBC), https://www.russiamatters.org/news/russia-ukraine-war-report-card/russia-ukraine-war-report-card-dec-23-2026
27. Yemen: https://www.aljazeera.com/news/2021/11/23/un-yemen-recovery-possible-in-one-generation-if-war-stops-now (UNDP)
28. Tigray: https://researchonline.lshtm.ac.uk/4676134 (0.1M, Tigray only, to mid-2022), https://en.wikipedia.org/wiki/Casualties_of_the_Tigray_war (0.6M)
