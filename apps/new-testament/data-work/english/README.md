# Catholic English New Testament

The reader uses **Douay–Rheims, Bishop Richard Challoner’s revision (1749–1752)**, a Catholic translation of the Latin Vulgate. The complete New Testament is extracted from [Project Gutenberg eBook 1581](https://www.gutenberg.org/ebooks/1581), whose catalog identifies the edition and marks the text public domain in the USA. The source file was last updated September 23, 2023. Its SHA256 is recorded in `metadata.json` and `credits.json`.

The 2023 complete-Bible source is used rather than the older Gutenberg NT-only eBook 1582. The older NT-only transcription omitted 1 Corinthians 9:21. The selected source contains this verse in full. Original book names such as Apocalypse are retained in metadata while familiar English names are used in navigation.

## Data

- `books/`: all 27 Catholic source books, 260 chapters, 7,949 source verse records.
- `aligned/`: 7,957 display rows paired with actual SBLGNT verse divisions.
- `alignment-report.json`: explicit adjustments, book-by-book text-preservation hashes, and 30 rows whose Catholic English text has no verse in the chosen Greek reading source.
- `metadata.json`, `credits.json`: source, edition, counts, and attribution.
- `gutenberg-license.txt`: retained source notices and full Gutenberg license.
- `versification-license.txt`: acknowledgment of STEPBible TVTMS research.

The scripture importer preserves the source wording and punctuation while normalizing whitespace. It retains 409 historical annotation paragraphs separately as `sourceNotes`; these are not part of scripture and should not be rendered inline as verse text.

## Alignment

The Catholic English is a Vulgate translation alongside a Greek critical edition. This is not word-level interlinear alignment. Explicit splits and joins retain original references, including `part: a/b` when a source verse is divided. The app follows actual SBLGNT numbering: Acts 19 ends at 40, II Corinthians 13 at 13, III John at 15, and Revelation 12 at 18. It does not assume generic KJV verse numbers.

Every original English word and punctuation mark survives exactly once in reading order. The importer verifies that concatenating all aligned English verses in each book exactly reproduces the original scripture text after whitespace normalization, and separately verifies preservation of historical annotations. Every Greek source verse has an English pairing. English-only verses, including John 7:53–8:11 and Romans 16:25–27, must remain readable with an edition notice rather than fabricated Greek.

Some textual differences cannot be resolved by changing verse numbers. For example, the Greek source includes the bracketed shorter ending of Mark within 16:8; the Catholic translation does not. Galatians 5:22–23 has an expanded Vulgate list. The sourced Douay–Rheims transcription of I John 2:14 lacks one repeated address to fathers found in the Greek; eBible’s Douay–Rheims has the same English reading. These editions are preserved rather than silently harmonized.

## Rebuild

From the project root, run `python scripts/english_build.py`, then `python scripts/english_align.py`, then `python scripts/english_credits.py`. The original Gutenberg complete-Bible text and the Greek source books must be present. The final integration script reads `aligned/` and `credits.json`.

Candidate numbering differences were researched using STEPBible TVTMS (Tyndale House, Cambridge, and STEPBible.org; CC BY 4.0), then verified against the actual Greek and English text. The full research tables and an unused older transcription are working sources, not runtime dependencies.
