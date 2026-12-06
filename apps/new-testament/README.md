# Koine — New Testament Reader

A complete static New Testament reader with freely licensed Greek, the Catholic Douay–Rheims translation, and word study in the same screen. The interface is adapted from the MIT-licensed Miqra reader. Reading requires no API key, database, or live third-party text request.

## Reader and coverage

- All 27 New Testament books and 260 chapters.
- 7,927 Greek verse records and 137,554 Greek word occurrences, each with its source lemma, part of speech, and morphology code.
- Complete Douay–Rheims New Testament: 7,949 source verse records paired into 7,957 display rows. Thirty rows retain Catholic English where this Greek edition has no verse.
- 5,461 lemmas linked to 5,604 dictionary entries; all Greek word occurrences have a sourced meaning. Three ambiguous lemmas retain alternative entries.
- 409 historical English annotation paragraphs retained separately from scripture.
- Tap a Greek word for its dictionary form, meanings, transliteration, and grammatical parsing in the persistent study panel. Saved chapters, reading position, and preferences use localStorage.

Coverage and provenance are in [dist/data/coverage.json](dist/data/coverage.json) and [dist/data/credits.json](dist/data/credits.json).

## Run locally

Serve the committed `dist/` directory with any static HTTP server. No dependency installation or UI compilation is required. Local JSON fetches require HTTP rather than a `file:` URL.

```sh
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. Hosting configuration is in `.openai/hosting.json`.

## Sources and edition boundaries

**Greek:** SBLGNT — MorphGNT edition 6.12, from [MorphGNT](https://github.com/morphgnt/sblgnt), commit `aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d`. This parsed distribution predates SBLGNT 1.2 and lacks John 7:53–8:11. Absent verses remain available in Catholic English with edition notices. Greek text, accents, punctuation, and double brackets are preserved; comparison sigla can be hidden for reading. The bracketed shorter ending within Mark 16:8 has its own note. See [Greek data notes](data-work/greek/DATA_NOTES.md).

**English:** Douay–Rheims, Challoner revision, a Catholic translation of the Latin Vulgate, from [Project Gutenberg eBook 1581](https://www.gutenberg.org/ebooks/1581), revision September 23, 2023. Explicit splits and joins pair its verse divisions with the actual Greek source, retaining original Catholic references. Every original English word and punctuation mark is preserved in book order after whitespace normalization. This is a parallel translation, not a word-level interlinear rendering. See [English source notes](data-work/english/README.md) and [alignment report](data-work/english/alignment-report.json).

**Dictionary:** [Dodson Greek Lexicon](https://github.com/biblicalhumanities/Dodson-Greek-Lexicon) and [MorphGNT Morphological Lexicon](https://github.com/morphgnt/morphological-lexicon). Exact lemma references preserve alternative senses and spelling differences. The 194 fallback entries provide a labeled concise gloss. Dictionary senses are not automatic contextual translations. Greek lemmas are dictionary forms; no Semitic-style consonantal roots are invented. Transliteration is scholarly-style romanization, not a pronunciation guide. See [lexical methodology](data-work/lexicon/README.md).

## Data layout

| Path | Contents |
| --- | --- |
| `dist/index.html`, `styles.css`, `app.js` | Static reader interface |
| `dist/morphology.mjs` | Decoder for the source Greek parsing codes |
| `dist/data/catalog.json` | Book/chapter navigation, verse numbers, counts |
| `dist/data/chapters/<book>/<chapter>.json` | Exact Greek tokens, lexical references, Catholic English, notes |
| `dist/data/lemma-index.json` | Exact source lemma to dictionary references |
| `dist/data/lexicon/<bucket>.json` | Dictionary shards |
| `dist/data/credits.json`, `dist/licenses/` | Shipped attributions and licenses |
| `scripts/` | Download, import, alignment, integration, validation |
| `data-work/` | Methodology, source pins, hashes, notices, working inputs |

Strong IDs use the initial numeric portion divided by 200, rounded down, for their shard. IDs such as `G30-2` distinguish duplicate Strong numbers; fallback `L...` entries use shard 0. Downloaded corpora and intermediate book/dictionary files are ignored in Git. Documentation, pinned metadata, compact reports, and deployable assets are retained.

## Rebuild and validate

Python 3 is required for preprocessing; the lexicon builder also requires PyYAML. Node.js is only needed for JavaScript syntax checks. Retain `data-work/greek/source-snapshot.json` and `scripts/lexicon_sources.json`: they identify the Greek commit and hash-pinned lexical inputs. The English download URL and expected SHA-256 are in `data-work/english/metadata.json` and `credits.json`.

```sh
python3 -m pip install PyYAML
python3 scripts/greek_download.py
python3 scripts/greek_build.py
python3 scripts/lexicon_fetch.py
python3 scripts/lexicon_build.py
curl -fL https://www.gutenberg.org/ebooks/1581.txt.utf-8 -o data-work/english/douay-rheims-complete-gutenberg.txt
```

Compare the downloaded English file's SHA-256 with the retained metadata before importing. A changed source requires review; do not silently replace the recorded edition. Then run:

```sh
python3 scripts/english_build.py
python3 scripts/english_align.py
python3 scripts/english_credits.py
python3 scripts/build_nt_data.py
python3 scripts/validate_nt_data.py
node --check dist/app.js
node --check dist/morphology.mjs
```

The validator uses generated working books to check Greek text and morphology preservation, complete English wording and order, lexical references, coverage, and absent-Greek notices. The aligner separately checks historical annotation preservation. Serving the committed app requires none of these working inputs.

## Licenses

| Component | Terms |
| --- | --- |
| Application code, including the Miqra-derived interface | MIT; see [LICENSE](LICENSE) |
| SBLGNT Greek text, edited by Michael W. Holmes | © 2010 Society of Biblical Literature and Logos Bible Software; CC BY 4.0 |
| MorphGNT parsing, lemmas, and Morphological Lexicon content | CC BY-SA 3.0 |
| Dodson Greek Lexicon | Public domain / CC0 1.0 |
| Douay–Rheims English | Public domain in the USA; retained Gutenberg notices accompany the source |
| STEPBible TVTMS alignment research | CC BY 4.0 |
| Gentium Plus, Inter, and Source Serif 4 fonts | SIL Open Font License |

Combined data using MorphGNT annotations or lexical mapping retains CC BY-SA 3.0 obligations. Underlying Greek text and public-domain definitions/English retain their separate terms. The MIT code license does not relicense text, lexicons, morphology, alignment data, or fonts. Full attribution and notices are included in `dist/licenses/` and `dist/data/credits.json`.

## Bookmarks

Use the bookmark icon beside any verse or **Bookmark chapter** at the chapter heading. Open **Books → Bookmarks** on a phone to return to a saved reference or remove it. Existing chapter bookmarks are preserved. Bookmarks use localStorage in the current browser and device; they are not synced between devices. If browser storage is unavailable, the interface reports that changes last only for the current visit.
