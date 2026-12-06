# Greek text and morphology build

The displayed Greek is the public-domain **Brenton Greek Septuagint with
Apocrypha**, from eBible's `grcbrent` distribution. Its original source labels,
punctuation, paragraph continuations, Psalm 151 and deuterocanonical books are
preserved. The 52 reading entries include Ezra–Nehemiah together in 23 chapters.
Daniel, Susanna and Bel are the Theodotion tradition printed by Brenton.

## Source inputs

`greek_sources.json` records download locations, commits and archive hashes.

- Greek text: https://ebible.org/details.php?id=grcbrent
- Greek rights: https://ebible.org/grcbrent/copyright.htm (public domain)
- MorphGNT: https://github.com/morphgnt/sblgnt, commit
  `aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d`; parsing and lemmatization
  CC BY-SA 3.0.
- Raw Morpheus intermediates: https://github.com/OpenScriptorium/lxx-morph,
  archived mirror commit `0a23df295de5e5710724c8b6e84edf99e89348aa` at
  https://git.sr.ht/~sethkush/lxx-morph. Open Scriptorium morphology data is
  licensed CC BY 4.0 by Seth Kushniryk. Perseus Morpheus is credited separately
  under CC BY-SA 3.0 US.

Only `*.worklist.jsonl` candidate lists and `*.resolved.jsonl` records are used.
**No finalized Open Scriptorium book JSON, AI disambiguation results, lexical
correction passes, or CATSS-overlay corrections are imported.** The Rahlfs
surface text is not displayed. Incomplete `morpheus_hint` records remain in a
separate, clearly labeled disclosure.

MorphGNT word-form analyses are listed before raw automatic candidates.
Equivalent encodings are collapsed while retaining both source references.
Case, canonical Unicode, final sigma, grave/acute accent and apostrophe
typography are normalized for matching. Only all-capital print forms have a
marked fallback that ignores diacritics. No analysis is assigned from a
dictionary gloss, guessed root, word ending or generated explanation.

An attested form may have a different role in a particular Septuagint verse.
The reader therefore presents **possible analyses**, not a newly edited
contextual morphological corpus. Classical dialect possibilities and source
errors can occur; absent analyses are left absent.

## Rebuild

Run from the project directory with Python 3 and Node installed:

```sh
python scripts/greek_fetch.py
python scripts/greek_build.py
```

Then complete the English and lexicon scripts documented in their respective
readmes, followed by:

```sh
python scripts/build_lxx_data.py
python scripts/validate_lxx_data.py
```

The official Greek archive uses a rolling URL. A future source change causes
a hash-check failure instead of an unreviewed text change. Retain the small
original archive privately when a long-term exact rebuild is required.

`data-work/` is build scratch and must not be published. Only `dist/` is served.
The completed build supplies compact per-chapter `analysisIndex` dictionaries.
The UI hydrates a word from `chapter.analysisIndex[token.analysisKey]`.

The validator checks every Greek source verse and paragraph continuation,
every aligned English row and source note, catalog labels, unique word ids,
all dictionary links, provenance restrictions and source hashes. Its complete
report is published at `data/validation-report.json`.

## Licensing

The public-domain Greek and English scriptures retain that status. Original
MorphGNT, Morpheus, Open Scriptorium, LSJ and Dodson notices remain attached to
their components. The combined mapping and data adaptation uses CC BY-SA 4.0.
All source attributions and changes are recorded in `data/credits.json` and
`licenses/`.
