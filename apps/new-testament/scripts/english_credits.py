#!/usr/bin/env python3
"""Generate provenance and retained notices for the Catholic English text."""
from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'data-work/english'
metadata = json.loads((WORK/'metadata.json').read_text())
report = json.loads((WORK/'alignment-report.json').read_text())
source = (WORK/'douay-rheims-complete-gutenberg.txt').read_text(encoding='utf-8-sig')
start = source.index('*** END OF THE PROJECT GUTENBERG EBOOK THE BIBLE, DOUAY-RHEIMS, COMPLETE ***')
header = source[:source.index('*** START OF THE PROJECT GUTENBERG EBOOK')]
(WORK/'gutenberg-license.txt').write_text(header + '\n\nRetained source notice for the public-domain English text. This reader extracts the New Testament and converts it to structured verse data; see credits.json for the changes.\n\n' + source[start:])

credits = {
    'name': 'Douay–Rheims Bible, Challoner revision',
    'shortName': 'Douay–Rheims',
    'language': 'English',
    'tradition': 'Catholic',
    'edition': 'Bishop Richard Challoner’s revision, 1749–1752',
    'textBasis': 'Latin Vulgate',
    'license': 'Public domain in the USA',
    'licenseUrl': 'https://www.gutenberg.org/ebooks/1581',
    'sourceUrl': 'https://www.gutenberg.org/ebooks/1581',
    'downloadUrl': 'https://www.gutenberg.org/ebooks/1581.txt.utf-8',
    'sourceTitle': 'The Bible, Douay-Rheims, Complete',
    'sourceRevision': '2023-09-23',
    'sourceSha256': metadata['sourceSha256'],
    'attribution': 'Public-domain Douay–Rheims, revised by Bishop Richard Challoner. Digital source: Project Gutenberg eBook 1581; transcription credited to Dennis McCarthy and Tad Book.',
    'notice': 'A free Catholic English translation of the Latin Vulgate, paired here with the SBLGNT Greek critical edition. It is a parallel translation, not an interlinear rendering of the Greek words.',
    'changes': 'New Testament extracted into 27 books and 260 chapters. Whitespace normalized; original wording and punctuation retained. Historical annotations stored separately from scripture. Explicit verse splits and joins follow the actual SBLGNT division, with original Douay–Rheims references retained. Source verses absent from the Greek reading text remain available in English.',
    'sourceVerseCount': metadata['totalVerses'],
    'alignedRowCount': report['counts']['alignedRows'],
    'englishOnlyRowCount': report['counts']['englishOnlyRows'],
    'wordingVerification': report['verification'],
    'alignmentResearch': {
        'name': 'STEPBible TVTMS, Translators’ Versification Traditions',
        'attribution': 'Tyndale House, Cambridge, and STEPBible.org',
        'sourceUrl': 'https://github.com/STEPBible/STEPBible-Data/tree/master/Versification',
        'license': 'CC BY 4.0',
        'licenseUrl': 'https://creativecommons.org/licenses/by/4.0/',
        'changes': 'Used to identify candidate verse-boundary differences. This reader’s explicit split/join rules were checked against the actual Douay–Rheims and SBLGNT texts; it does not use a KJV-based automatic remapping.'
    },
    'editionChecks': [
        'https://ebible.org/engDRA/copyright.htm',
        'https://ebible.org/engDRA/1CO09.htm',
        'https://ebible.org/engDRA/1JN02.htm',
        'https://ebible.org/engDRA/1TH01.htm'
    ]
}
(WORK/'credits.json').write_text(json.dumps(credits,ensure_ascii=False,indent=2))
(WORK/'versification-license.txt').write_text('Versification research acknowledgment\n\nSTEPBible TVTMS: Translators’ Versification Traditions with Methodology for Standardisation.\nCredit: Tyndale House, Cambridge, and STEPBible.org.\nSource: https://github.com/STEPBible/STEPBible-Data/tree/master/Versification\nLicensed CC BY 4.0: https://creativecommons.org/licenses/by/4.0/\n\nUsed to identify candidate differences. The explicit English split/join rules were checked against the actual source texts; notes and structured alignment are adapted for this reader. Full upstream tables are not included in the reader’s deployed assets.\n')
(WORK/'README.md').write_text('''# Catholic English New Testament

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
''')
print(json.dumps({'credits':str(WORK/'credits.json'),'alignmentRows':report['counts']['alignedRows'],'adjustedRows':report['counts']['adjustedRows']},indent=2))
