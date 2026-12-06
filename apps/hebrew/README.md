# Miqra — Hebrew Bible Reader

A complete, self-contained static reader for Sefaria's Hebrew Bible, with aligned KJV English and inline word study. No API key, server database, or live third-party text request is required for reading.

## Reader

- All books of the traditional Tanakh, presented as 39 separately navigable entries in Torah / Prophets / Writings order.
- 929 Hebrew chapters and 23,206 verse records.
- Original Sefaria MAM Unicode text and combining-mark order preserved.
- Explicit qamatz qatan U+05C7: teal, outline enlarged 22%. Hataf qamatz U+05B3: terracotta, outline enlarged 14%. Ordinary qamatz U+05B8 unchanged.
- KJV English aligned to Hebrew coordinates, with superscriptions, divided verses and different KJV references labeled.
- Word meanings, lexical forms, prefixes/suffixes, Hebrew and Aramaic morphology, and sourced roots in a persistent study panel. On phones the panel sits below the reading area, without a modal or external navigation.
- Font-size controls, dark mode, optional translation and cantillation, verse and chapter bookmarks, and remembered chapter/preferences in localStorage.

## Running

Serve `dist/` using a static HTTP server. There is no dependency installation or build step for the UI. Opening `index.html` directly with a `file:` URL is not supported because chapters and dictionary shards use local fetch requests.

```sh
python -m http.server 8000 --directory dist
```

Open http://localhost:8000. Deployment configuration is in `.openai/hosting.json`.

## Source structure

- `dist/index.html`, `dist/styles.css`, `dist/app.js`: reader interface.
- `dist/morphology.mjs`: dependency-free OSHB morphology decoder.
- `dist/data/catalog.json`: navigation and coverage.
- `dist/data/chapters/<book>/<chapter>.json`: Hebrew tokens, matched word analyses, aligned English.
- `dist/data/lexicon/<bucket>.json`: dictionary shards of 200 Strong numbers; shard 0 also contains prefix keys.
- `dist/data/credits.json` and `dist/licenses/`: attribution and license details.
- `scripts/build_data.py`: conservative corpus alignment and production asset generation.
- `scripts/validate_data.py`: full-corpus preservation, coverage, dictionary integrity and difficult alignment checks.
- `scripts/build_fonts.py`: generation of Miqra Frank, derived from the Taamey Frank CLM typeface used by Sefaria.
- `scripts/morphology_fetch.py`, `scripts/morphology_sources.json`: pinned upstream data and hashes.
- `data-work/sefaria/sefaria_download.py`, `sefaria_tokenize.py`: Sefaria download and HTML/qere normalization.
- `data-work/kjv/kjv_build.py`: KJV import and verse alignment.
- `data-work/morphology/`: morphology/lexicon normalization scripts and source documentation.

Large raw downloaded corpora are ignored in Git. The deployable corpus is committed, so the reader runs immediately from its source checkout. Rebuilding the source data requires the documented upstream downloads. Python preprocessing uses the standard library except font generation, which requires fontTools.

## Data and editorial boundaries

Hebrew comes directly from Sefaria's *Miqra according to the Masorah* (MAM), retrieved on 2026-12-06 UTC. Qere is displayed when Sefaria specifies it; ketiv survives as an annotation. Cantillation can be hidden in the interface without modifying stored text. Footnotes are separated from reading text.

Morphology comes from Open Scriptures Hebrew Bible. Alignment uses ordered exact consonantal matches, explicit qere/ketiv alternatives and documented word-division cases; it does not manufacture grammatical parses from spelling heuristics. Approximately 99.73% of displayed words receive analysis. Remaining edition variants are explicitly labeled. Pointing or word-division differences have provenance notes. Joshua 21:36–37 are absent in MAM and are labeled; their KJV text remains available.

The KJV text is eBible/CrossWire's standardized 1769 edition, including its real Psalm superscriptions. The alignment preserves every numbered KJV Old Testament verse and all 116 titles. Concatenation was checked against the complete source wording, including punctuation and casing. Hebrew/KJV numbering differences use the UBS/Paratext and Copenhagen Alliance crosswalks, OSHB notes, and documented Sefaria-specific divisions.

Lexicon meanings are dictionary senses, not automatically generated contextual translations. Roots come from the Open Scriptures/BDB lexical index and documented derivation links. Some etymologies are proposed or uncertain; the UI preserves those caveats. Particles and other entries may have no securely identified verbal root. Strong's old dictionary usage lists remain available under a disclosure.

The vowel colors identify the two encoded signs requested. They are a reading aid for the O/A distinction, not a complete pronunciation system; actual vowel quality depends on the reader's tradition.

## Validation

```sh
node --check dist/app.js
node --check dist/morphology.mjs
python scripts/validate_data.py
```

The data validator requires raw preprocessing inputs when comparing production data to Sefaria. Browser QA covered desktop and phone-size layouts, selecting words, the two colored vowels in Genesis 13:3, dark mode, mobile book/chapter navigation, saving chapters, and two-part KJV Psalm headings. No external tracking or analytics code is included.

## Licenses

Application code: MIT (see `LICENSE`). MAM Hebrew and derived alignment retain their own attribution/share-alike terms, not the application-code license. OSHB and lexical datasets are CC BY 4.0. KJV is public domain in the United States; rights vary by country. Miqra Frank derives from Yoram Gnat’s Taamey Frank CLM and is under GPL v2 with the retained font-embedding exception. Its corresponding editable source, original font, and modification script ship in `dist/assets/font-source/miqra-frank-source.zip`. Inter and Source Serif 4 remain under the SIL Open Font License. Full current attribution and notices ship in `dist/data/credits.json` and `dist/licenses/`.

## Bookmarks

Use the bookmark icon beside any verse or **Bookmark chapter** at the chapter heading. Open **Books → Bookmarks** on a phone to return to a saved reference or remove it. Existing chapter bookmarks are preserved. Bookmarks use localStorage in the current browser and device; they are not synced between devices. If browser storage is unavailable, the interface reports that changes last only for the current visit.
