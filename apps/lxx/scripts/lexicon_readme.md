# Septuagint lexical data

The reader uses **Liddell–Scott–Jones (Perseus)** as its first dictionary, with
**Dodson** and the **MorphGNT Morphological Lexicon** as additional sources. It
does not generate meanings or treat an English verse translation as a word
gloss. A lookup returns dictionary senses; it does not decide which sense is
intended in the current Septuagint verse.

## Sources and permissions

1. Henry George Liddell and Robert Scott, *A Greek-English Lexicon*, revised and
   augmented by Sir Henry Stuart Jones with Roderick McKenzie. Oxford: Clarendon
   Press, 1940. Machine-readable text: Perseus Project, Tufts University, 1995.
   Source: <https://github.com/PerseusDL/lexica>, commit
   `1c34cdf756c63cf37db61bd366d733431dbd7aa0`. The repository license and each
   source XML header specify **CC BY-SA 4.0**. Text provided under a CC BY-SA
   license by Perseus Digital Library, <http://www.perseus.tufts.edu/>, with
   funding from the National Endowment for the Humanities.
2. John Jeffrey Dodson, *Greek Lexicon*, converted by Ulrik Sandborg-Petersen;
   XML by the Biblical Humanities community. Source:
   <https://github.com/biblicalhumanities/Dodson-Greek-Lexicon>, commit
   `74f70358d4acfaf2f980bf2feb58ab7115cbbcbc`. **CC0 / public domain.**
3. James Tauber and MorphGNT contributors, *Morphological Lexicon of the Greek
   New Testament*. Source: <https://github.com/morphgnt/morphological-lexicon>.
   **CC BY-SA 3.0.** The exact commit and source-file hashes are pinned in
   `lexicon_sources.json`. This supplies explicit Strong-number cross-references
   and concise glosses where the Dodson cross-reference has no entry.

The combined lexical mapping and adapted LSJ representation are distributed
under **CC BY-SA 4.0**. Each underlying component retains its stated license.
Source license and attribution files are copied into `compiled/licenses/`.
The conversion changes representation and extracts source text; it makes no
editorial corrections to the dictionaries.

## Rebuild

Python dependencies: `lxml` and `PyYAML`. Run from the project root:

```sh
python scripts/lexicon_fetch.py
python scripts/lexicon_lsj.py
python scripts/lexicon_build.py --inventory data-work/greek/lexicon-inventory.json
python scripts/lexicon_validate.py
```

`lexicon_fetch.py` verifies every download against the SHA-256 hash in
`scripts/lexicon_sources.json`. Large raw source XML files and preprocessing
caches belong in `data-work/lexicon/`, not the web application. The separate
Greek pipeline creates the candidate/hint inventory.

## Output contract

All publishable outputs are in `data-work/lexicon/compiled/`:

- `lemma-index.json`: exact source lemma strings mapped to `{keys, matchType,
  note?, crossReferenceNote?}`. An unmatched lemma has an empty `keys` array.
- `shards/*.json`: dictionary entries keyed by source ID. `LSJ50171` is in
  `lsj-50.json` (floor of its numeric ID divided by 1,000). `G2424` is in
  `12.json` (floor divided by 200). Supplementary `L...` records use `0.json`.
  Preserve suffixes on source IDs such as `LSJ35863a` and `G30-2`.
- Each entry has `id`, `lemma`, `citation`, `gloss`, `definition`,
  `transliteration`, `source`, `sourceUrl`, `license`, and `definitionNote`.
  `strong` is empty for dictionaries without a Strong number. LSJ entries also
  retain `sourceId` and describe the excerpt type in `previewKind`.
- `credits.json`, `coverage.json`, `validation-report.json`, and `licenses/`
  document provenance, matching limits, and validation.
- `lexicon.json` is the combined build artifact for validation. Runtime clients
  should fetch the individual shards instead of this whole file.

The supplied build selects 17,340 entries: 11,826 LSJ, 5,317 Dodson, and 197
MorphGNT entries. It retains additional provisional and MorphGNT lemma mappings
so future corpus builds cannot silently lose a known lookup. The final corpus
coverage report is the authority for token-level coverage.

## Matching and interpretation

Lookup normalizes Unicode composition, capitalization, final-sigma typography,
apostrophe typography, and LSJ's lexicographic vowel-length marks. Accents,
breathings, diaereses, and iota subscripts remain distinct. It performs no
edit-distance matching, blanket accent stripping, or inference from the
surface word. Explicit MorphGNT lexical cross-references are retained and
labeled even when their printed dictionary headword differs.

LSJ homographs are preserved as separate entries. Entries from multiple
dictionaries are additional lexical alternatives, not multiple verified
meanings of the current word occurrence. LSJ is listed first because its broad
ancient-Greek coverage better suits the Septuagint than an exclusively New
Testament dictionary. For example, LSJ's entry for `Ἰησοῦς` supplies **Joshua**,
and `χριστός` includes **anointed**; the complete entries provide their contexts.

The LSJ conversion renders Beta Code as Unicode and converts the entry to
plain text. Short previews sample the opening translation phrase of major
senses. Explicit comparative Sanskrit/Latin/etc. snippets are excluded from
the preview but retained in the full entry. When no translation phrase exists,
the preview uses a source-supplied proper name or clearly labeled opening
excerpt. Some rare source entries contain Greek explanations without an
English translation; the reader does not invent one.

The XML's compact `type="gloss"` records sometimes combine neighboring
headwords. For these records, only the indexed primary headword's segment is
retained, stopping before the second `<orth>` heading. Other embedded headings
are never indexed as equivalent headwords. Validation checks the resulting
selected records against the source and confirms that a trimmed record has
exactly one headword.

Candidate-lemma occurrence counts can exceed word counts because a word may
have several possible analyses. They must not be advertised as token-level
dictionary coverage. The reading-data integrator reports whether each actual
word has at least one dictionary lookup and distinguishes complete analyses
from incomplete source hints. A lexical match never upgrades an incomplete
hint into a verified grammatical analysis.

Greek dictionary headwords are not Semitic-style consonantal roots. The
transliteration is scholarly romanization, not a pronunciation guide.
