#!/usr/bin/env python3
"""Pair the complete Catholic Douay–Rheims NT with actual SBLGNT coordinates.

This is verse alignment, not an interlinear translation. The English is from
the Latin Vulgate and retains textual differences. Explicit splits/joins below
preserve every source word; the final assertion proves whole-book preservation.
Do not replace SBLGNT numbering with a generic KJV versification table.
"""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import json, re, hashlib

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'data-work/english'
OUT = WORK / 'aligned'
OUT.mkdir(parents=True, exist_ok=True)
norm = lambda s: re.sub(r'\s+', ' ', s).strip()
metadata = json.loads((WORK / 'metadata.json').read_text())
books = {b['id']: json.loads((WORK/'books'/(b['id']+'.json')).read_text()) for b in metadata['books']}
original = deepcopy(books)
rows = {bid: {(c, v['n']): deepcopy(v) for c, chapter in enumerate(book['chapters'], 1) for v in chapter} for bid, book in books.items()}
changes = []

def split(verse, marker):
    """Split at a verified English clause boundary, with explicit source parts."""
    assert verse['text'].count(marker) == 1, (verse, marker)
    at = verse['text'].index(marker)
    assert 0 < at < len(verse['text'])
    a, b = deepcopy(verse), deepcopy(verse)
    a['text'], b['text'] = verse['text'][:at].strip(), verse['text'][at:].strip()
    for ref in a['refs']: ref['part'] = 'a'
    for ref in b['refs']: ref['part'] = 'b'
    b.pop('sourceNotes', None)
    return a, b

def join(*verses):
    result = {'n': verses[0]['n'], 'text': ' '.join(v['text'] for v in verses),
              'refs': [r for v in verses for r in v['refs']]}
    notes = [note for v in verses for note in v.get('sourceNotes', [])]
    if notes: result['sourceNotes'] = notes
    return result

def record(bid, explanation):
    changes.append({'book': books[bid]['book'], 'explanation': explanation})

# Matthew 17:14 is two SBLGNT verses; source 15–26 follow one number later.
r = rows['matthew']; a,b = split(r.pop((17,14)), 'saying: Lord, have pity')
for v in range(26,14,-1): r[17,v+1] = r.pop((17,v))
r[17,14],r[17,15] = a,b
record('matthew', 'Douay–Rheims 17:14 is split at “saying”; 17:15–26 are displayed at Greek 17:16–27.')

# Mark: the fear of the disciples is a separate verse in the Greek edition.
r = rows['mark']; r[4,40],r[4,41] = split(r[4,40], 'And they feared exceedingly:')
for v in range(49,0,-1): r[9,v+1] = r.pop((9,v))
r[9,1] = r.pop((8,39))
record('mark', 'Douay–Rheims 4:40 is divided between Greek 4:40–41. Douay–Rheims 8:39 becomes Greek 9:1, and 9:1–49 follows at Greek 9:2–50.')

r = rows['luke']; called,sent = split(r[7,19], 'and sent them to Jesus, saying:')
r[7,18],r[7,19] = join(r[7,18],called),sent
record('luke', 'The opening clause of Douay–Rheims 7:19, John calling two disciples, is joined to Greek 7:18; the sending remains at Greek 7:19.')

# John: two Catholic source verses form Greek 6:51, while Catholic 11:56
# contains both the search for Jesus and the authorities’ instruction.
r = rows['john']; r[6,51] = join(r[6,51],r.pop((6,52)))
for v in range(53,73): r[6,v-1] = r.pop((6,v))
r[11,56],r[11,57] = split(r[11,56], 'And the chief priests and Pharisees')
record('john', 'Douay–Rheims 6:51–52 is joined at Greek 6:51; 6:53–72 follows at Greek 6:52–71. Douay–Rheims 11:56 is divided at the chief priests’ commandment into Greek 11:56–57.')

# Acts: Stephen’s vision, final prayer, and Saul’s consent cross different
# boundaries. Each source fragment is retained exactly once.
r = rows['acts']; a,b = split(r.pop((7,55)), 'And he said: Behold')
last,consent = split(r.pop((7,59)), 'And Saul was consenting to his death.')
for v in range(58,55,-1): r[7,v+1] = r.pop((7,v))
r[7,55],r[7,56],r[7,60] = a,b,last
r[8,1] = join(consent,r[8,1])
a,b = split(r.pop((14,6)), 'and were there preaching the gospel.')
for v in range(27,6,-1): r[14,v+1] = r.pop((14,v))
r[14,6],r[14,7] = a,b
record('acts', 'Douay–Rheims 7:55 is divided into Greek 7:55–56; source 7:56–59 follows at Greek 7:57–60. Saul’s consent from the end of source 7:59 begins Greek 8:1. Source 14:6 is divided at the preaching clause, and source 14:7–27 follows at Greek 14:8–28. Both editions have Acts 19:40 as their final verse; no artificial verse 41 is added.')

# Both halves of Douay–Rheims 1 Corinthians 9:21 are present in Gutenberg
# #1581 (the older #1582 transcription had accidentally omitted this verse).
r = rows['i-corinthians']; law,without = split(r[9,21], 'To them that were without the law')
r[9,20],r[9,21] = join(r[9,20],law),without
record('i-corinthians', 'The first clause of Douay–Rheims 9:21 (“under the law”) is joined to Greek 9:20; its second clause (“without the law”) remains at Greek 9:21.')

r = rows['ii-corinthians']; r[1,23],r[1,24] = split(r[1,23], 'not because we exercise dominion')
record('ii-corinthians', 'Douay–Rheims 1:23 is divided at “not because” into Greek 1:23–24. Both editions have 13 verses in chapter 13; their numbering already agrees.')

r = rows['ephesians']; manifest,light = split(r[5,13], 'for all that is made manifest is light.')
r[5,13],r[5,14] = manifest,join(light,r[5,14])
record('ephesians', 'The concluding clause of Douay–Rheims 5:13, concerning what is made manifest, begins Greek 5:14.')

r = rows['philippians']; brethren,saints = split(r[4,22], 'All the saints salute you:')
r[4,21],r[4,22] = join(r[4,21],brethren),saints
record('philippians', 'The opening sentence of Douay–Rheims 4:22 is joined to Greek 4:21. Philippians 1:16–17 already follows the SBLGNT order, so no KJV-style swap is applied.')

r = rows['i-thessalonians']; grace,thanks = split(r[1,2], 'We give thanks to God always for you all:')
r[1,1],r[1,2] = join(r[1,1],grace),thanks
a,b = split(r.pop((4,11)), 'and that you walk honestly')
for v in range(17,11,-1): r[4,v+1] = r.pop((4,v))
r[4,11],r[4,12] = a,b
record('i-thessalonians', 'The opening greeting in Douay–Rheims 1:2 is joined to Greek 1:1. Douay–Rheims 4:11 is divided before the instruction to walk honestly into Greek 4:11–12; source 4:12–17 follows at Greek 4:13–18.')

r = rows['ii-thessalonians']; a,b = split(r.pop((2,10)), 'Therefore God shall send them')
for v in range(16,10,-1): r[2,v+1] = r.pop((2,v))
r[2,10],r[2,11] = a,b
record('ii-thessalonians', 'Douay–Rheims 2:10 is divided at “Therefore God” into Greek 2:10–11; source 2:11–16 follows at Greek 2:12–17.')

r = rows['iii-john']; r[1,14],r[1,15] = split(r[1,14], 'Peace be to thee.')
record('iii-john', 'Douay–Rheims verse 14 is divided before “Peace be to thee” into Greek verses 14–15.')

# This is a genuine Vulgate/critical-Greek textual difference; do not reorder
# the Catholic list merely to resemble the Greek or invent extra Greek words.
for v in (22,23):
    rows['galatians'][5,v]['note'] = 'The Douay–Rheims follows the Vulgate’s expanded list of fruits of the Spirit; its wording and verse boundary differ from this Greek edition.'
for v in (11,12):
    rows['i-thessalonians'][2,v]['note'] = 'The English and Greek arrange the clauses about exhorting and comforting in a different order across verses 11–12. The Catholic source wording and verse references are preserved.'
rows['i-john'][2,14]['note'] = 'This Greek verse repeats an address to fathers that is absent from the Douay–Rheims transcription used here. The texts are preserved as supplied by their respective editions.'

counts = Counter(); missing_greek = []; reports = []
for bid,book in books.items():
    data = rows[bid]
    # Equality includes every original word and punctuation in original order.
    before = norm(' '.join(v['text'] for c in original[bid]['chapters'] for v in c))
    after = norm(' '.join(data[k]['text'] for k in sorted(data)))
    assert before == after, (bid, 'English source wording changed or duplicated')
    assert Counter(n for c in original[bid]['chapters'] for v in c for n in v.get('sourceNotes',[])) == Counter(n for v in data.values() for n in v.get('sourceNotes',[])), (bid,'annotation loss')
    greek = json.loads((ROOT/'data-work/greek/books'/(bid+'.json')).read_text())
    gcoords = {(c,v['n']) for c,ch in enumerate(greek['chapters'],1) for v in ch}
    assert gcoords <= data.keys(), (bid, 'unpaired Greek coordinates', sorted(gcoords-data.keys()))
    chapters = [[] for _ in book['chapters']]
    for (c,n),verse in sorted(data.items()):
        verse['n'] = n
        if len(verse['refs']) != 1 or verse['refs'][0].get('part') or verse['refs'][0]['chapter'] != c or verse['refs'][0]['verse'] != n:
            labels = [f"{r['book']} {r['chapter']}:{r['verse']}{r.get('part','')}" for r in verse['refs']]
            verse['note'] = 'Catholic source reference: ' + '; '.join(labels) + '. The English is paired with the Greek verse division; its original wording is preserved.'
            counts['adjustedRows'] += 1
        if (c,n) not in gcoords:
            missing_greek.append({'book':book['book'],'id':bid,'chapter':c,'verse':n,'refs':verse['refs']})
        chapters[c-1].append(verse)
    book['chapters'] = chapters
    book['alignmentNotice'] = 'A Catholic translation of the Latin Vulgate paired with a Greek critical edition. These are parallel texts, not an interlinear translation; some wording and verse boundaries differ.'
    (OUT/(bid+'.json')).write_text(json.dumps(book,ensure_ascii=False,separators=(',',':')))
    counts['books'] += 1; counts['chapters'] += len(chapters); counts['alignedRows'] += len(data)
    reports.append({'book':book['book'],'id':bid,'sourceVerses':sum(len(c) for c in original[bid]['chapters']),'alignedRows':len(data),'greekVerses':len(gcoords),'sourceTextSha256':hashlib.sha256(before.encode()).hexdigest(),'alignedTextSha256':hashlib.sha256(after.encode()).hexdigest(),'wordingPreserved':True})
counts['sourceVerses'] = metadata['totalVerses']; counts['sourceNotes'] = metadata['sourceNotes']; counts['englishOnlyRows'] = len(missing_greek)
report = {'counts':dict(counts),'books':reports,'adjustments':changes,'englishOnlyRows':missing_greek,'verification':'For every book, whitespace-normalized concatenation of every aligned English row equals the original Douay–Rheims scripture text exactly, including punctuation. All historical annotations are retained exactly once. Every Greek source verse has a nonempty English pairing.','scope':'Explicit verse splits/joins preserve source references. The Catholic Vulgate tradition and SBLGNT critical text are not word-for-word equivalent; no word-level English alignment is claimed.'}
(WORK/'alignment-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(dict(counts),indent=2))
print(json.dumps(missing_greek,ensure_ascii=False,indent=2))
