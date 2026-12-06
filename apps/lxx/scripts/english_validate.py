#!/usr/bin/env python3
"""Check complete USFM text against serialized English using a separate scanner."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'data-work/english'


def norm(s):return ' '.join(s.split())


def source_text(source):
    # An independent character scanner removes markup, never translated content.
    # All metadata before the first chapter is excluded; introductions/headings
    # within chapters remain in the expected reading text.
    s=source[source.index('\\c '):]
    out=[];i=0
    while i<len(s):
        if s[i]!='\\':out.append(s[i]);i+=1;continue
        m=re.match(r'\\(\+?[A-Za-z]+\d*)(\*)?',s[i:])
        assert m,(i,s[i:i+40])
        marker,closing=m.groups();i+=m.end()
        if closing:continue
        if i<len(s) and s[i] in ' \t':i+=1
        if marker in {'c','v'}:
            while i<len(s) and not s[i].isspace():i+=1
        elif marker in {'f','x'}:
            end=s.index('\\'+marker+'*',i);i=end+len(marker)+2
        elif marker in {'va','vp'}:
            end=s.index('\\'+marker+'*',i);i=end+len(marker)+2
    return norm(''.join(out))


def rendered_text(book):
    pieces=[]
    for c,rows in enumerate(book['chapters'],1):
        meta=book.get('chapterMeta',{}).get(str(c),{})
        pieces.extend(meta.get('intro',[]))
        pieces.extend(h['text'] for h in meta.get('headings',[]) if h.get('before') is None)
        for v in rows:pieces.append(v['text'])
    return norm(' '.join(pieces))


def main():
    results=[];total_notes=0;total_words=0;total_rows=0
    for p in sorted((ROOT/'books').glob('*.json')):
        book=json.loads(p.read_text());src=(ROOT/'raw'/book['sourceFile']).read_text()
        expected=source_text(src);actual=rendered_text(book)
        assert actual==expected,('Reading text changed/dropped',book['id'], next(((i,a,b) for i,(a,b) in enumerate(zip(actual,expected)) if a!=b),None))
        source_notes=len(re.findall(r'\\(?:f|x)\s',src))
        output_notes=sum(len(v.get('sourceNotes',[])) for c in book['chapters'] for v in c)+sum(len(m.get('sourceNotes',[])) for m in book.get('chapterMeta',{}).values())
        assert source_notes==output_notes,(book['id'],'notes dropped',source_notes,output_notes)
        rows=sum(map(len,book['chapters']))
        assert rows==len(re.findall(r'^\\v\s',src,re.M)),(book['id'],'row omitted')
        assert not re.search(r'\\(?:add|sc|it|f|x)\b',actual)
        words=len(actual.split());total_words+=words;total_notes+=source_notes;total_rows+=rows
        results.append({'id':book['id'],'sourceFile':book['sourceFile'],'sourceSha256':hashlib.sha256(src.encode()).hexdigest(),'readingTextSha256':hashlib.sha256(actual.encode()).hexdigest(),'words':words,'sourceRows':rows,'notes':source_notes,'entireReadingTextExact':True})
    assert len(results)==52 and total_rows==28616 and total_notes==2746
    report={'independentRawUsfmScanner':True,'allBookReadingTextExact':True,'allSourceNotesCountPreserved':True,'books':52,'sourceRows':total_rows,'sourceNotes':total_notes,'wordsIncludingHeadingsAndIntroduction':total_words,'results':results}
    (ROOT/'validation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))

if __name__=='__main__':main()
