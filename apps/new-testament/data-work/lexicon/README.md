# Greek lexical data

All 5,461 lemmas in the selected MorphGNT SBLGNT corpus (137,554 printed word occurrences) have a source-based lexical entry. This is lexical-meaning coverage, not a claim of automatic context-specific translation.

## Production inputs

- `lexicon.json`: entries keyed by dictionary ID.
- `lemma-index.json`: an object mapping each exact MorphGNT lemma to `{keys: [...], matchType, note?}`.
- `shards/<bucket>.json`: ready-to-serve dictionary shards. For IDs beginning G, extract the initial numeric part and divide by200, flooring. Other IDs belong to bucket0.
- `coverage.json`: counts, ambiguities, and integrity report.
- `credits.json`: source/attribution/license details.

An entry has `id`, `strong` (empty if not supplied), `lemma`, `citation`, `gloss`, `definition`, `transliteration`, `source`, `sourceUrl`, `license`, and optionally `pos` / `definitionNote`.

## Sources

**Dodson Greek Lexicon** by John Jeffrey Dodson, converted by Ulrik Sandborg-Petersen, with XML maintained by the Biblical Humanities community. The repository explicitly declares all its forms public domain and supplies CC0 1.0.

https://github.com/biblicalhumanities/Dodson-Greek-Lexicon

**Morphological Lexicon of the Greek New Testament** by James Tauber and the MorphGNT contributors, content licensed CC BY-SA3.0. Its explicit lemma-to-Strong cross-references resolve spelling/lemmatization differences.194 missing Dodson headwords receive concise glosses from this freely licensed dataset. Those are marked with `definitionNote`; they do not pretend to have longer Dodson dictionary entries.

https://github.com/morphgnt/morphological-lexicon

The combined mapping is distributed under CC BY-SA3.0; underlying Dodson definitions remain public domain. The license notice, source readmes, pinned source commits and SHA256 hashes are retained.

## Matching

1. Use the exact source lemma's explicit MorphGNT Strong mapping.
2. Where a Strong number has two source entries, select the exact accented headword or documented citation form; retain alternatives otherwise.
3. Use exact NFC-equivalent Dodson headword only if no explicit map exists.
4. Use MorphGNT's own lexical gloss if no Dodson entry can be identified.
5. One documented exception maps the new middle-voice lemma συναπάγομαι to G4879. Dodson's own entry under συναπάγω explicitly gives the middle-voice meaning.

The process uses no accent-stripping, edit-distance guesses or invented word roots. It never changes the printed Greek text. Duplicate Strong numbers G30 and G518 have distinct IDs with -2 suffixes, so do not parse the entire ID tail as a number.

Three lemmas (`βάτος`, `μήν`, `ἄπειμι`) have multiple dictionary alternatives. Preserve those alternatives and their index note; source morphology remains specific to the clicked occurrence.

Transliteration is generated scholarly-style romanization of the dictionary headword. It shows long eta/omega and rough breathing; it is not a phonetic pronunciation guide.

## Rebuild

`python scripts/lexicon_fetch.py` retrieves hash-pinned inputs. With the Greek lemma inventory present, `python scripts/lexicon_build.py` recreates all outputs and asserts complete lemma/occurrence coverage. Build requires PyYAML.
