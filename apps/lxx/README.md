# Septuaginta — Septuagint Reader

A static Greek Septuagint reader with Brenton’s English translation, word study
on the same screen, and chapter and verse bookmarks. It shares the reading
design of Miqra and Koine. Reading assets are bundled with the application;
there is no API key, database, or live third-party text service.

## Reading and coverage

The selected edition contains **52 reading entries and 1,104 chapters**,
including Psalm 151, the deuterocanonical books, and 1–4 Maccabees. Ezra and
Nehemiah form one 23-chapter entry. Daniel, Susanna, and Bel follow the
Theodotion tradition printed by Brenton. This is a reader for this particular
edition, not a collection of every Septuagint recension or every church’s canon.

The validated build contains:

| Measure | Count |
| --- | ---: |
| Display rows, including edition notices and the unnumbered introduction | 28,619 |
| Greek word occurrences, including the Lamentations introduction | 577,381 |
| Words with complete possible analyses | 526,688 (91.22%) |
| Words with limited hints only | 18,550 (3.21%) |
| Words with no available analysis | 32,143 (5.57%) |
| Words with at least one sourced dictionary lookup | 543,388 (94.11%) |
| Selected dictionary entries | 17,340 |
| Preserved English footnotes and cross-references | 2,746 |

Dictionary coverage includes 18,156 hint-only lookups, recorded separately from
525,232 lookups through complete candidate analyses. These figures measure
availability, not contextual accuracy. See [coverage](dist/data/coverage.json)
and the [validation report](dist/data/validation-report.json).

## Texts and references

**Greek:** the public-domain [Brenton Greek Septuagint with Apocrypha](https://ebible.org/details.php?id=grcbrent),
distributed by eBible as `grcbrent`. Printed words, accents, breathings,
punctuation, paragraph continuations, and source labels are preserved.

**English:** Sir Lancelot Charles Lee Brenton’s public-domain translation,
[eBible edition `eng-Brenton`](https://ebible.org/find/details.php?id=eng-Brenton).
Its traditional wording and documented corrections to the printed diglot are
retained. This is the selected electronic Brenton edition, not Updated Brenton
or LXX2012. English is paired by verse; it is not a word-level interlinear.

Septuagint Psalms and Jeremiah use this edition’s numbering. Lettered verse
labels remain addressable. Notes explain Sirach 7’s explicit clause alignment,
Sirach’s prologue, and Esther’s additions. Brenton’s twenty English-only verses
at 1 Samuel 17:12–31 remain visible without supplied Greek. Proverbs 30 contains
the source’s redirection notice to chapter 24. The unnumbered Lamentations
introduction is retained. See [English source notes](source-notes/english/README.md)
and the [alignment report](dist/data/english-alignment-report.json).

## Word study

Tap a Greek word to open meanings, dictionary forms, transliteration, and
available grammatical features in the persistent study panel. Case, number,
gender, person, tense, voice, and mood appear only when supplied by the source.

Analyses are matched **by word form**, not edited as contextual parsing of the
Septuagint. MorphGNT’s attested forms and independent raw Perseus Morpheus
candidates are retained as possibilities. The Morpheus archive contributes
pre-disambiguation records, without importing finalized AI analyses or
CATSS-overlay corrections. Incomplete hints have their own disclosure.
Alternative parses remain visible; an unrecognized form remains unrecognized.

LSJ is the first dictionary, followed by Dodson and supplementary MorphGNT
entries. Definitions are source-supplied senses, not generated translations of
the selected verse. Homographs and explicit source cross-references remain
distinct. Greek lemmas are dictionary forms; no consonantal roots are inferred.
Romanization is a transliteration, not a prescribed pronunciation. Methodology:
[Greek analysis](scripts/greek_readme.md) and [lexicons](scripts/lexicon_readme.md).

## Bookmarks and phone shortcut

Use the bookmark beside a verse or **Bookmark chapter** above the reading.
Return through **Books → Bookmarks**. Bookmarks, reading position, and display
preferences use this browser’s `localStorage`; they do not sync between devices.
The interface reports when bookmarks cannot be saved persistently.

For a phone shortcut, open the published reader in your browser and use its
Share button or menu → **Add to Home Screen**, or **Install** when offered.
Browser wording varies. The shortcut opens the reader directly.

## Run and data layout

Serve the committed `dist/` directory over HTTP. No UI compilation is needed:

```sh
python3 -m http.server 8000 --directory dist
```

Open <http://localhost:8000>. JSON fetches require HTTP rather than `file:` URLs.

| Path | Purpose |
| --- | --- |
| `dist/index.html`, `styles.css`, `app.js` | Reader interface |
| `dist/morphology.mjs` | MorphGNT and Morpheus feature decoder |
| `dist/data/catalog.json` | Navigation and exact verse labels |
| `dist/data/chapters/<book>/<chapter>.json` | Greek, English, notes, and analysis references |
| `dist/data/lemma-index.json`, `lexicon/` | Lemma mappings and dictionary shards |
| `dist/data/credits.json`, `dist/licenses/` | Provenance and licenses |
| `scripts/`, `source-notes/` | Reproducibility and methodology |

Each chapter deduplicates analysis records in `analysisIndex`; the UI hydrates
words through `chapter.analysisIndex[token.analysisKey]`. Verse IDs are strings,
including suffixes such as `17a`; never convert them to integers. Routing and
bookmarks preserve those IDs, for example `#sir/7/17a`.

## Rebuild and licenses

Preprocessing requires Python 3, `lxml`, PyYAML, Git, and Node for validation.
The fetch scripts restore the pinned source snapshots before import. Source
manifests pin commits and hashes; changed rolling downloads require review.
Large working inputs stay in ignored `data-work/`; serving `dist/` needs none
of them.

```sh
python3 scripts/greek_fetch.py
python3 scripts/greek_build.py
python3 scripts/english_fetch.py
python3 scripts/english_build.py
python3 scripts/english_align.py
python3 scripts/english_validate.py
python3 scripts/lexicon_fetch.py
python3 scripts/lexicon_lsj.py
python3 scripts/lexicon_build.py --inventory data-work/greek/lexicon-inventory.json
python3 scripts/lexicon_validate.py
python3 scripts/build_lxx_data.py
python3 scripts/validate_lxx_data.py
```

Application code is MIT licensed. Brenton Greek/English and Dodson are public
domain; Dodson also supplies a CC0 dedication. Perseus LSJ is CC BY-SA 4.0;
MorphGNT analysis and lexical content are CC BY-SA 3.0; Open Scriptorium’s raw
morphology archive is CC BY 4.0, with Perseus Morpheus separately credited under
CC BY-SA 3.0 US. Fonts use the SIL Open Font License. The combined data
adaptation and lexical mapping use CC BY-SA 4.0; individual components retain
their original terms. Full attribution, source links, changes, and bibliography
are in [credits](dist/data/credits.json), with retained notices in
[licenses](dist/licenses/).
