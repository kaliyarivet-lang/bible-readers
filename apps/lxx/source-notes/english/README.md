# Brenton English corpus for the Septuagint reader

## Edition and rights

The reading text is the **original-language-style Brenton Septuagint, eBible edition (`eng-Brenton`)**, downloaded from eBible's distribution mirror:

- Catalog: <https://ebible.org/find/details.php?id=eng-Brenton>
- Public-domain notice: <https://ebible.org/eng-Brenton/copyright.htm>
- Exact download: <https://harmony.cx/Scriptures/eng-Brenton_usfm.zip>
- eBible’s privacy page lists `harmony.cx` among its own domains: <https://harmony.cx/privacy.php>.
- Archive retained as `eng-Brenton-current_usfm.zip`.
- SHA-256: `19ea0ae9e48118d60b9d4e352df737d33de7694c069111eda18906a11895ed1c`.
- The retained `raw/copr.htm` says generated **3 December 2026** from source files dated **2 December 2026**.
- Attribution: **Sir Lancelot Charles Lee Brenton; public domain**.

This is not LXX2012, Updated Brenton, or an unlabelled KJV substitution. Its archaic wording and Greek forms of names are retained. The electronic edition's own Errata (`raw/101-XXCeng-Brenton.usfm`) documents corrections to errors in the 1870 printed diglot, sometimes comparing Brenton's 1844 wording or the Authorized Version, which Brenton himself adapted for some Apocryphal books. Accordingly, the UI should call this **“Brenton Septuagint · eBible edition,”** rather than claim it is a diplomatic transcription of one specific 1851 printing.

Historical context is supplied by the International Organization for Septuagint and Cognate Studies: <https://septuaginta.uni-goettingen.de/ioscs/brenton/>. That page distinguishes the 1844 English-only edition, 1851 Greek edition, and circa-1870 diglot. Its historical wording is not incorporated into the reading text.

### Supplemental books and 4 Maccabees

All active books come from the publisher's `eng-Brenton` corpus. No other translator's text was added by this build. In particular, the 4 Maccabees source was checked against the independent Brenton transcription at Christian Classics Ethereal Library:

- Attribution page: <https://www.ccel.org/ccel/brenton/lxx2/files/MaccabeesIV/index.html>
- Full historic text: <https://www.ccel.org/ccel/brenton/lxx2/files/MaccabeesIV/4mac.txt>

CCEL attributes that text to Brenton, and its opening and closing match the eBible book. Small punctuation, spelling, and electronic-correction differences between witnesses do not indicate a different modern translation. The chosen corpus remains the pinned eBible edition throughout.

## Files and reproduction

Run from the project root (the directory containing `scripts/` and `data-work/`).
Build the paired Greek catalog before the English alignment step:

```sh
python scripts/english_fetch.py
python scripts/english_build.py
python scripts/english_align.py
python scripts/english_validate.py
```

These commands require only Python's standard library. `english_fetch.py` downloads the **current pinned official archive only**, checks the SHA-256 above, and extracts all 52 scripture files, seven ancillary USFM files, and the publisher's accompanying notices. If the archive is already retained, it verifies and reuses that file. If the official URL later serves different bytes, the script stops without replacing the source: use the retained archive with the recorded hash to reproduce this edition.

`english_build.py` needs only that current archive and its extracted USFM; it checks the complete raw-file inventory and every file's bytes against the pinned archive. Neither the older fallback archive nor the alternate Nehemiah research file is required. `english_align.py` reads the paired Greek book metadata from `data-work/greek/catalog.json`. `english_validate.py` uses a separate character scanner to check the complete scripture text against the raw USFM, including paragraph continuations, headings, and the Lamentations introduction.

Historical Nehemiah comparison is an optional research operation:

```sh
python scripts/english_build.py --audit-alternate-nehemiah
```

That optional flag requires the separately retained older `eng-Brenton_usfm.zip` (SHA-256 `93496ef23f7ff2427c32f5d353089dee73e82975ab92c80a00663fb333c57e32`) and `alternate-nehemiah/17-NEHeng-Brenton.usfm`. It neither downloads those files nor changes the active reading books. A normal fresh reproduction skips this audit and remains complete.

- `books/{id}.json`: normalized source books, before any cross-edition clause alignment.
- `aligned/{id}.json`: ready to merge with Greek reading rows.
- `metadata.json`: edition, provenance, counts and source inventory.
- `fetch-manifest.json`: verified official archive, extracted file inventory, and the explicit absence of a historical-source dependency.
- `alignment-report.json`: exceptional joins and exact reconstruction checks.
- `validation-report.json`: independent full-text and note-count validation, with per-book hashes.
- `source-audit.json`: every normalized original source verse, from the current archive.
- `duplicate-nehemiah.json`: optional research output containing the alternate standalone Nehemiah source from an older fallback archive.
- `duplicate-nehemiah-differences.json`: optional research output recording 44 text/spelling/punctuation difference groups in the alternate Nehemiah file.
- `ancillary-source-material.json`: retained raw USFM for seven frontmatter/appendix files; these are not presented as scripture verses.
- `raw/`: original USFM, copyright notice, and archive signature.

## Coverage

There are **52 active book entries**, **1,104 chapters**, and **28,616 original English source rows**. One source row is only the Proverbs 30 redirection notice, leaving **28,615 source rows with scripture text**. All **2,746 source footnotes and cross-references** are retained. The independent scanner verifies **745,821 whitespace-separated words including headings and the Lamentations introduction** against the original USFM after stripping presentation markup.

The aligned result has **28,618 rows**: **28,597 Greek rows with English**, **20 English-only source readings**, and **one note-only source notice**. Sirach 7's two original English verses are displayed as four clauses to match four Greek source rows. Every original English verse can be reconstructed exactly by its recorded source reference and clause part.

The corpus includes Tobit, Judith, Greek Esther, Wisdom, Sirach, Baruch, the Letter of Jeremiah, Greek Daniel with its expanded chapter 3, Susanna, Bel and the Dragon, 1–4 Maccabees, 1 Esdras, the Prayer of Manasseh, and Psalm 151. It follows the contents of the selected Septuagint edition. No claim is made that every book belongs to every church's canon.

### Book identity and numbering

Book IDs are lowercase USFM IDs, matching the Greek source. In particular:

- `ezr` is **Ezra and Nehemiah**, with 23 chapters; chapters 11–23 contain Nehemiah. An older fallback archive had a separate `NEH`, a differently numbered duplicate with 44 minor textual/orthographic difference groups and 99.53% word-sequence similarity. The active reader uses the current `EZR` wording that accompanies the Greek source. The current official archive no longer includes that standalone `NEH`. The older alternate source is retained separately under `alternate-nehemiah/`, not silently substituted.
- `esg` is Greek Esther, including the additions in their source positions.
- `dag` is Greek Daniel as printed in the paired source, with `sus` and `bel` separately available.
- Source book headings call 1–2 Samuel “Kings I–II” and 1–2 Kings “Kings III–IV.” Original English reference labels are retained in `refs`.
- Psalms use Septuagint numbering. Superscriptions that are included in numbered source rows remain there.
- Jeremiah follows the source's Septuagint chapter order, not the common Hebrew/English order.
- Verse labels are **strings**. Suffixes such as `1b`, `24a`, and `1h` are genuine source keys and must never be parsed as integers for routing or bookmarks.

### Documented alignment exceptions

1. **Sirach 7:16–17:** English 7:16 is split after “sinners,” and English 7:17 after “greatly:”. The four exact clauses map in this order to Greek `16`, `17`, `17a`, `17b`; original references record parts `a` and `b`. This reflects the different clause order without rewriting any words.
2. **1 Samuel / Kings I 17:12–31:** The English contains Brenton's Alexandrine appendix reading, whereas the paired Greek text has no verses at these labels. All 20 English verses remain visible with `englishOnly:true` and an edition note. No Greek text is fabricated.
3. **Proverbs 30:** The English source contains only a footnote at `30:1`, referring the reader to chapter 24. The Greek chapter contains no verse. The aligned row has `noteOnly:true` and an empty translation string, not a fake verse.
4. **Sirach prologue:** Original source labels `1:1`–`1:1g` contain the prologue; main-text 1:1 is keyed `1:1h`. `nLabel` distinguishes “Prologue 1” through “Prologue 8,” and displays the main text as “1,” while preserving canonical source keys for navigation.
5. **Lamentations introduction:** The unnumbered prefatory sentence is retained in `chapterMeta['1'].intro`. It must be shown before verse 1, not dropped or mistaken for a numbered verse.

## Schema

```json
{
  "id": "sir",
  "book": "Sirach",
  "chapters": [[
    {
      "n": "1",
      "nLabel": "Prologue 1",
      "text": "Whereas many and great things ...",
      "refs": [{"book": "Sirach", "chapter": 1, "verse": "1"}],
      "prologue": true
    }
  ]],
  "chapterMeta": {
    "1": {
      "headings": [{"before": null, "text": "The Prologue to the Wisdom of Jesus the son of Sirach"}]
    }
  }
}
```

Optional row fields include `sourceNotes` (array of strings), `note` (alignment/editorial explanation), `englishOnly`, `noteOnly`, `heading`, and `segments` (source heading/text paragraph segments). Optional `refs[].part` identifies exact clause divisions. Book-level `notes` explain the edition's numbering.
