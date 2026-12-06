#!/usr/bin/env python3
"""Normalize the pinned, public-domain eBible Brenton English USFM edition.

No English translation is generated. Only USFM presentation markers and whitespace
are normalized. Every source verse, footnote, cross-reference and prose preamble is
retained. Comparing an older standalone NEH file is optional provenance research;
the normal build needs only the pinned current official archive.
"""
from __future__ import annotations
import argparse, difflib, hashlib, json, re, zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / 'data-work/english'
RAW = ROOT / 'raw'
SOURCE_URL = 'https://harmony.cx/Scriptures/eng-Brenton_usfm.zip'
SOURCE_SHA256 = '19ea0ae9e48118d60b9d4e352df737d33de7694c069111eda18906a11895ed1c'
NON_SCRIPTURE = {'FRT','INT','BAK','OTH','XXA','XXB','XXC'}
MARKER = re.compile(r'\\\+?[A-Za-z]+\d*\*|\\\+?[A-Za-z]+\d*[ \t]?')
FOOTNOTE = re.compile(r'\\(?P<kind>f|x)\s+(?P<body>.*?)\\(?P=kind)\*', re.S)


def norm(text):
    return re.sub(r'\s+', ' ', text).strip()


def plain(text):
    return norm(MARKER.sub('', text))


def clean(text):
    notes=[]
    def extract(m):
        kind=m.group('kind')
        body=re.sub(r'^\S+\s*','',m.group('body'),count=1)
        note=plain(body)
        notes.append(('Cross-reference: ' if kind=='x' else '')+note)
        return ''
    text=FOOTNOTE.sub(extract,text)
    if re.search(r'\\(?:f|x)\b', text):
        raise ValueError('Unclosed USFM note: '+text[:120])
    label=None
    match=re.search(r'\\v[ap]\s+(.*?)\\v[ap]\*',text,re.S)
    if match: label=plain(match.group(1))
    text=re.sub(r'\\v[ap]\s+.*?\\v[ap]\*','',text,flags=re.S)
    return plain(text), notes, label


def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')


def parse(path):
    source=path.read_text(encoding='utf-8-sig')
    bid=re.search(r'^\\id\s+(\S+)',source).group(1)
    title=plain(re.search(r'^\\h\s+(.*)$',source,re.M).group(1))
    book={'id':bid.lower(),'book':title,'sourceFile':path.name,'chapters':[], 'chapterMeta':{}}
    chapter=None; current=None; mode='text'; front=[]; raw_records=[]
    for lineno,line in enumerate(source.splitlines(),1):
        if not line.strip(): continue
        match=re.match(r'^\\([A-Za-z]+\d*)\s*(.*)$',line)
        if not match:
            if current is not None:current['_segments'].append((mode,line))
            elif plain(line):front.append(line)
            continue
        marker,body=match.groups()
        if marker in {'id','h','toc1','toc2','toc3','mt1','mt2'}:continue
        if marker=='c':
            chapter=int(body.strip()); current=None; mode='text'
            if chapter!=len(book['chapters'])+1:raise ValueError((bid,'noncontiguous chapter',chapter))
            book['chapters'].append([])
            continue
        if marker=='v':
            if chapter is None:raise ValueError((bid,'verse before chapter'))
            n, _, body=body.partition(' ')
            if any(v['n']==n for v in book['chapters'][-1]):raise ValueError((bid,chapter,n,'duplicate'))
            current={'n':n,'_segments':[(mode,body)],'refs':[{'book':title,'chapter':chapter,'verse':n}]}
            book['chapters'][-1].append(current)
            continue
        if marker in {'p','nb','b','d','ip','is1','is2','s1','s2'}:
            if marker=='d':mode='heading'
            elif marker in {'p','nb','ip'}:mode='text'
            if not body.strip():continue
            if marker in {'is1','is2','s1','s2'}:
                meta=book['chapterMeta'].setdefault(str(chapter or 1),{})
                meta.setdefault('headings',[]).append({'before':current['n'] if current else None,'text':plain(body)})
            elif current is not None:
                current['_segments'].append((mode,body))
            elif chapter is not None:
                meta=book['chapterMeta'].setdefault(str(chapter),{})
                text,notes,label=clean(body)
                key='headings' if mode=='heading' else 'intro'
                if key=='headings':meta.setdefault(key,[]).append({'before':None,'text':text})
                else:meta.setdefault(key,[]).append(text)
                if notes:meta.setdefault('sourceNotes',[]).extend(notes)
            else:front.append(body)
            continue
        raise ValueError((path.name,lineno,'unhandled marker',marker,line[:100]))
    if front:
        book['intro']=[clean(s)[0] for s in front]
    for chapter_no,chapter_rows in enumerate(book['chapters'],1):
        for row in chapter_rows:
            segments=row.pop('_segments')
            text,notes,label=clean(' '.join(s for _,s in segments))
            row['text']=text
            if notes:row['sourceNotes']=notes
            if label:row['nLabel']=label
            text_segments=[]
            for kind,raw in segments:
                s,_,_=clean(raw)
                if s:text_segments.append({'kind':kind,'text':s})
            if any(s['kind']=='heading' for s in text_segments):
                row['segments']=text_segments
                if all(s['kind']=='heading' for s in text_segments):row['heading']=True
            raw_records.append({'chapter':chapter_no,'n':row['n'],'text':text,'sourceNotes':notes})
            if '\\' in text:raise ValueError((bid,chapter_no,row['n'],'raw marker survived'))
    if not book['chapterMeta']:book.pop('chapterMeta')
    return book,raw_records


def audit_alternate_nehemiah(ezr):
    """Optional historical comparison; never changes the active reading books."""
    alternate=ROOT/'alternate-nehemiah/17-NEHeng-Brenton.usfm'
    older_archive=ROOT/'eng-Brenton_usfm.zip'
    older_sha256='93496ef23f7ff2427c32f5d353089dee73e82975ab92c80a00663fb333c57e32'
    if not alternate.is_file() or not older_archive.is_file():
        raise FileNotFoundError('Optional Nehemiah audit requires the retained older eng-Brenton_usfm.zip and alternate-nehemiah/17-NEHeng-Brenton.usfm. Omit --audit-alternate-nehemiah for the complete current-corpus build.')
    assert hashlib.sha256(older_archive.read_bytes()).hexdigest()==older_sha256
    with zipfile.ZipFile(older_archive) as older:
        assert older.read(alternate.name)==alternate.read_bytes()
    neh,_=parse(alternate)
    assert len(neh['chapters'])==13 and len(ezr['chapters'])==23
    nrows=[v for c in neh['chapters'] for v in c]
    erows=[v for c in ezr['chapters'][10:] for v in c]
    assert len(nrows)==len(erows)==389
    nwords=' '.join(v['text'] for v in nrows).split()
    ewords=' '.join(v['text'] for v in erows).split()
    matcher=difflib.SequenceMatcher(None,nwords,ewords,autojunk=False)
    duplication=[]
    for tag,i,j,k,l in matcher.get_opcodes():
        if tag!='equal':
            duplication.append({'operation':tag,'standaloneNehemiah':' '.join(nwords[i:j]),'ezraAndNehemiah':' '.join(ewords[k:l]),'standaloneWordOffset':i,'combinedWordOffset':k})
    assert matcher.ratio()>0.99, 'Standalone Nehemiah is not substantially a duplicate'
    dump(ROOT/'duplicate-nehemiah-differences.json',duplication)
    dump(ROOT/'duplicate-nehemiah.json',neh)
    return {'activeSource':False,'auditOptional':True,'auditPerformed':True,
        'source':'Older eBible archive mirrored at https://raw.githubusercontent.com/basil/bible/master/sources/eng-Brenton_usfm.zip',
        'olderArchiveSha256':older_sha256,'chapters':13,'rows':len(nrows),
        'mapsTo':'Ezra and Nehemiah chapters 11–23','textExact':False,
        'wordSequenceSimilarity':round(matcher.ratio(),6),'textDifferenceGroups':len(duplication),
        'note':'This alternate is absent from the current source archive and is retained only as provenance research. The reader uses the matching current EZR source without substituting its words.'}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--audit-alternate-nehemiah',action='store_true',help='Also compare the separately retained older Nehemiah duplicate; not needed to reproduce the reading corpus.')
    args=cli.parse_args()
    archive=ROOT/'eng-Brenton-current_usfm.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==SOURCE_SHA256
    with zipfile.ZipFile(archive) as pinned:
        expected={name for name in pinned.namelist() if name.endswith('.usfm')}
        assert {path.name for path in RAW.glob('*.usfm')}==expected, 'Raw USFM inventory differs from the pinned archive; run english_fetch.py.'
        for path in RAW.glob('*.usfm'):
            assert pinned.read(path.name)==path.read_bytes(), ('Raw file differs from pinned archive',path.name)
    books={};audit={};ancillary=[]
    for path in sorted(RAW.glob('*.usfm')):
        bid=re.search(r'^\\id\s+(\S+)',path.read_text()).group(1)
        if bid in NON_SCRIPTURE:
            ancillary.append({'id':bid.lower(),'file':path.name,'text':path.read_text(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
            continue
        book,records=parse(path);books[book['id']]=book;audit[book['id']]=records
    assert len(books)==52
    duplicate_audit={'activeSource':False,'auditOptional':True,'auditPerformed':False,
        'note':'The current official archive contains Ezra and Nehemiah as one 23-chapter book and no standalone NEH file. Historical duplicate comparison is optional and is not required to build or validate the active corpus.'}
    if args.audit_alternate_nehemiah:
        duplicate_audit=audit_alternate_nehemiah(books['ezr'])
    for bid,book in books.items():dump(ROOT/'books'/f'{bid}.json',book)
    dump(ROOT/'source-audit.json',audit)
    dump(ROOT/'ancillary-source-material.json',ancillary)
    metadata={
        'translation':'Brenton Septuagint','edition':'eBible Brenton English Septuagint (eng-Brenton)',
        'translator':'Sir Lancelot Charles Lee Brenton','license':'Public domain',
        'catalogUrl':'https://ebible.org/find/details.php?id=eng-Brenton',
        'copyrightUrl':'https://ebible.org/eng-Brenton/copyright.htm',
        'downloadUrl':SOURCE_URL,'mirrorOwnershipUrl':'https://harmony.cx/privacy.php','archive':archive.name,'archiveSha256':SOURCE_SHA256,
        'sourceFilesDated':'2026-12-02','archiveGenerated':'2026-12-03',
        'editionNote':"The eBible edition preserves Brenton's traditional English and includes its documented corrections of errors in the 1870 printed diglot. It is not Updated Brenton or LXX2012. Presentation markers and whitespace are normalized; translation words, source notes and cross-references are retained.",
        'bookCount':len(books),'chapterCount':sum(len(b['chapters']) for b in books.values()),
        'sourceRows':sum(len(c) for b in books.values() for c in b['chapters']),
        'sourceTextRows':sum(bool(v['text']) for b in books.values() for c in b['chapters'] for v in c),
        'sourceNotes':sum(len(v.get('sourceNotes',[])) for b in books.values() for c in b['chapters'] for v in c),
        'duplicateNehemiah':duplicate_audit,
        'books':[{'id':b['id'],'book':b['book'],'chapters':len(b['chapters']),'rows':sum(map(len,b['chapters']))} for b in books.values()],
        'supplementalBookAttribution':{
            '4ma':{'translation':'Brenton','evidence':'eBible eng-Brenton source header and independent CCEL Brenton text, with matching opening and closing text. No inserted modern translator is credited.',
                   'sourceUrl':'https://www.ccel.org/ccel/brenton/lxx2/files/MaccabeesIV/index.html','textUrl':'https://www.ccel.org/ccel/brenton/lxx2/files/MaccabeesIV/4mac.txt'},
        },
    }
    dump(ROOT/'metadata.json',metadata)
    print(json.dumps({k:metadata[k] for k in ['bookCount','chapterCount','sourceRows','sourceTextRows','sourceNotes','duplicateNehemiah']},indent=2))

if __name__=='__main__':main()
