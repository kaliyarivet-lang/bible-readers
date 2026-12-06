# KJV English text and Hebrew verse alignment

## Text

The reader uses the **King James Version (standard 1769 text)**, supplied by
the **CrossWire Bible Society and eBible.org**. The Scripture text is public
domain. The source is not an AI translation.

- Reading and provenance: https://ebible.org/eng-kjv/
- Edition information: https://ebible.org/find/show.php?id=eng-kjv
- Copyright statement: https://ebible.org/eng-kjv/copyright.htm
- Machine-readable source: https://ebible.org/Scriptures/eng-kjv_usfx.zip

`eng-kjv_usfx.xml` was extracted from that source. The build script removes
layout markup, notes, cross-references, and paragraph symbols while preserving
the KJV wording. It retains the actual KJV Psalm superscriptions.

## Verse alignment

The book, chapter and verse coordinate of each output row is **Sefaria's Hebrew
coordinate**. Each `refs` list gives the matching KJV reference(s), because KJV
numbering is different in portions of many books.

The baseline crosswalk is the United Bible Societies/Paratext English-to-original
mapping, also maintained by the Copenhagen Alliance:

- https://github.com/ubsicap/versification_json/blob/master/examples/eng.vrs
- https://github.com/Copenhagen-Alliance/versification-specification
- https://github.com/Copenhagen-Alliance/versification-specification/blob/master/versification-mappings/standard-mappings/eng.json

The raw `.vrs` format is used because the JSON representation loses repeated
keys for the two-verse titles of Psalms 51, 52, 54, and 60. The alignment was
checked against the KJV references embedded in Open Scriptures Hebrew Bible:
https://github.com/openscriptures/morphhb/tree/master/wlc

The remaining explicit, reviewed adjustments are:

- Exodus 20 and Deuteronomy 5: Sefaria combines four short commandments into a
  single Hebrew verse, changing subsequent verse numbering in those chapters.
- Numbers 25–26: Sefaria keeps the introductory clause with 26:1.
- I Samuel 20:42 / 21:1, I Kings 18:33–34, 20:2–3, 22:21–22, 22:43–44,
  and I Chronicles 12:4–5: text boundaries occur within a KJV verse. The exact
  KJV text is divided into labelled `a`/`b` portions; no wording is rewritten.
- Nehemiah 7:67: Sefaria includes the horses-and-mules clause. It aligns to
  KJV 7:67–68. The following Hebrew verse is KJV 7:69.
- Psalm 13:6 combines KJV 13:5–6.
- Isaiah 63:19 combines KJV 63:19 and 64:1.
- KJV Psalm titles are unnumbered. `verse: 0` and `heading: true` explicitly
  distinguish these superscriptions from numbered KJV verses. When the Hebrew
  title is part of verse 1, its KJV wording is included with that verse.

The derived alignment is available under **CC BY-SA 4.0**, with attribution to
the Copenhagen Alliance, UBS/SIL, and Open Scriptures; the public-domain KJV
wording retains its own status. Original license statements are included in
this directory.

## Output and verification

`aligned/<Sefaria_Book_Name>.json` has `chapters`, a zero-based array of chapters,
each a zero-based array of English records:

```json
{
  "text": "...exact KJV wording...",
  "refs": [{"book": "Joel", "chapter": 2, "verse": 28}],
  "note": "Optional explanation of a split, merge or heading",
  "heading": false
}
```

`part` may appear in a reference as `a` or `b`. Render `verse: 0` as
**KJV superscription**, not as a numbered Bible verse. `note` and `heading` are
omitted when unnecessary.

The current build contains:

- 39 separately navigable books representing all 24 traditional Tanakh books;
- 929 Hebrew chapters and 23,206 Sefaria verse records;
- every one of the KJV Old Testament's 23,145 numbered verses;
- 116 KJV Psalm superscriptions;
- no missing English records or unused numbered KJV verses.

`coverage.json` contains counts and representative difficult cases.
`crosscheck.json` compares the parsed text to a second KJV distribution
(https://github.com/aruljohn/Bible-kjv): 23,099 verses agree after punctuation
and spacing normalization. The remaining 46 have minor edition/spelling
differences. The reader consistently retains eBible's text, including its
archaic spelling; it does not silently mix editions.

Rebuild with `python data-work/kjv/kjv_build.py` after obtaining the Sefaria
normalized corpus.
