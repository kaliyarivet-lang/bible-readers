"""Build a complete KJV parallel text in Sefaria's Hebrew verse coordinates.

Primary text: eBible.org/CrossWire, standard 1769 KJV, public domain.
Versification: Copenhagen Alliance/UBS eng.vrs, checked against OSHB notes.
The few split verses are divided at explicit, reviewed textual boundaries;
their wording is copied verbatim and parts are labelled, not retranslated.
"""
from pathlib import Path
from collections import defaultdict, Counter
import json, re, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent
BOOKS = [
 ('GEN','Genesis'),('EXO','Exodus'),('LEV','Leviticus'),('NUM','Numbers'),
 ('DEU','Deuteronomy'),('JOS','Joshua'),('JDG','Judges'),('RUT','Ruth'),
 ('1SA','I Samuel'),('2SA','II Samuel'),('1KI','I Kings'),('2KI','II Kings'),
 ('1CH','I Chronicles'),('2CH','II Chronicles'),('EZR','Ezra'),('NEH','Nehemiah'),
 ('EST','Esther'),('JOB','Job'),('PSA','Psalms'),('PRO','Proverbs'),
 ('ECC','Ecclesiastes'),('SNG','Song of Songs'),('ISA','Isaiah'),('JER','Jeremiah'),
 ('LAM','Lamentations'),('EZK','Ezekiel'),('DAN','Daniel'),('HOS','Hosea'),
 ('JOL','Joel'),('AMO','Amos'),('OBA','Obadiah'),('JON','Jonah'),('MIC','Micah'),
 ('NAM','Nahum'),('HAB','Habakkuk'),('ZEP','Zephaniah'),('HAG','Haggai'),
 ('ZEC','Zechariah'),('MAL','Malachi')]
NAMES = dict(BOOKS)

def normal(text):
    return re.sub(r'\s+', ' ', text.replace('¶', '')).strip()

def inner_text(element):
    if element.tag in ('f','x'): return ''
    return (element.text or '') + ''.join(inner_text(c)+(c.tail or '') for c in element)

def parse_usfx():
    verses, titles = {}, {}
    tree = ET.parse(ROOT/'eng-kjv_usfx.xml').getroot()
    for b in tree.findall('book'):
        code=b.get('id')
        if code not in NAMES: continue
        chapter, verse = 0, None
        buffer=[]
        def walk(e):
            nonlocal chapter, verse, buffer
            if e.tag in ('f','x','id','h','toc','s','ide'): return
            if e.tag == 'p' and e.get('sfm') in ('mt','ms','imt','is','ip'): return
            if e.tag == 'c':
                chapter=int(e.get('id')); verse=None; return
            if e.tag == 'd':
                titles[code,chapter] = normal(inner_text(e)); return
            if e.tag == 'v':
                assert verse is None, (code,chapter,verse)
                verse=int(e.get('id')); buffer=[]; return
            if e.tag == 've':
                assert verse is not None
                verses[code,chapter,verse]=normal(''.join(buffer))
                verse=None; buffer=[]; return
            if verse is not None and e.text: buffer.append(e.text)
            for child in e:
                walk(child)
                if verse is not None and child.tail: buffer.append(child.tail)
        walk(b)
    assert len(verses)==23145, len(verses)
    assert all(verses.values())
    return verses,titles

TEXT,TITLES = parse_usfx()

def expand(s):
    m=re.fullmatch(r'(\w+) (\d+):(\d+)(?:-(\d+))?',s.strip())
    if not m: return []
    book,ch,start,end=m.groups()
    return [(book,int(ch),v) for v in range(int(start),int(end or start)+1)]

INVERSE = defaultdict(list)
for line in (ROOT/'eng.vrs').read_text().splitlines():
    line=line.strip()
    if not line or line.startswith('#') or '=' not in line: continue
    en,he = map(expand,line.split('=',1))
    if not en or not he or en[0][0] not in NAMES: continue
    assert len(en)==len(he), line
    for er,hr in zip(en,he): INVERSE[hr].append(er)

def reference(code,ch,v,part=None):
    d={'book':NAMES[code],'chapter':ch,'verse':v}
    if part: d['part']=part
    return d

def item(refs, note=None, heading=False, texts=None):
    texts=texts or [TITLES[(b,c)] if v==0 else TEXT[b,c,v] for b,c,v in refs]
    result={'text':' '.join(texts),'refs':[reference(*r) for r in refs]}
    if note: result['note']=note
    if heading: result['heading']=True
    return result

def split_text(ref,separator):
    s = TEXT[ref] if ref[2] else TITLES[ref[:2]]
    assert s.count(separator)==1, (ref, separator, s)
    i=s.index(separator)
    return s[:i].rstrip(),s[i:].lstrip()

# Explicit split/merge boundaries match the Hebrew clauses and OSHB verse notes.
SPLITS={
 ('1SA',20,42): split_text(('1SA',20,42),'And he arose'),
 ('1KI',18,33): split_text(('1KI',18,33),'and said, Fill four barrels'),
 ('1KI',20,2): split_text(('1KI',20,2),'Thus saith Ben-hadad'),
 ('1KI',22,22): split_text(('1KI',22,22),'And he said, I will go forth'),
 ('1KI',22,43): split_text(('1KI',22,43),'nevertheless the high places'),
 ('1CH',12,4): split_text(('1CH',12,4),'and Jeremiah'),
}

PARTS={
 ('1SA',20,42):[(('1SA',20,42),'a')],
 ('1SA',21,1):[(('1SA',20,42),'b')],
 ('1KI',18,33):[(('1KI',18,33),'a')],
 ('1KI',18,34):[(('1KI',18,33),'b'),(('1KI',18,34),None)],
 ('1KI',20,2):[(('1KI',20,2),'a')],
 ('1KI',20,3):[(('1KI',20,2),'b'),(('1KI',20,3),None)],
 ('1KI',22,21):[(('1KI',22,21),None),(('1KI',22,22),'a')],
 ('1KI',22,22):[(('1KI',22,22),'b')],
 ('1KI',22,43):[(('1KI',22,43),'a')],
 ('1KI',22,44):[(('1KI',22,43),'b')],
 ('1CH',12,4):[(('1CH',12,4),'a')],
 ('1CH',12,5):[(('1CH',12,4),'b')],
}

for c in (51,52,54,60):
    ref=('PSA',c,0)
    SPLITS[ref]=split_text(ref,'when he strove' if c==60 else 'when ')
    PARTS[('PSA',c,1)]=[(ref,'a')]
    PARTS[('PSA',c,2)]=[(ref,'b')]

SPECIAL={
 ('PSA',13,6): [('PSA',13,5),('PSA',13,6)],
 ('ISA',63,19): [('ISA',63,19),('ISA',64,1)],
 ('NEH',7,67): [('NEH',7,67),('NEH',7,68)],
}

def build_verse(code,ch,v):
    key=code,ch,v
    if key in PARTS:
        refs=[];chunks=[]
        for er,part in PARTS[key]:
            refs.append(reference(*er,part))
            chunks.append(SPLITS[er][0 if part=='a' else 1] if part else TEXT[er])
        result={'text':' '.join(chunks),'refs':refs,
                'note':'KJV verse divisions differ; the matching KJV wording is shown here.'}
        if all(x['verse']==0 for x in refs):
            result['heading']=True
            result['note']='Part of the unnumbered KJV superscription.'
        return result
    if key in SPECIAL:
        return item(SPECIAL[key],note='These KJV verses form one Hebrew verse.')
    # Sefaria's lower-accent verse grouping combines four short commandments.
    if code=='EXO' and ch==20 and v>=13:
        ers=[(code,ch,n) for n in range(13,17)] if v==13 else [(code,ch,v+3)]
    elif code=='DEU' and ch==5 and v>=17:
        ers=[(code,ch,n) for n in range(17,21)] if v==17 else [(code,ch,v+3)]
    else:
        ers=INVERSE.get(key,[key])
    heading=all(r[2]==0 for r in ers)
    result=item(ers,heading=heading)
    if heading:
        result['note']='Unnumbered superscription in the KJV.'
    elif len(ers)>1:
        result['note']='These KJV verses form one Hebrew verse.'
    elif code=='PSA' and v==1 and (code,ch) in TITLES:
        # In these psalms the Hebrew title is part of verse 1.
        result['text']=TITLES[code,ch]+' '+result['text']
        result['note']='Includes the KJV superscription, which is part of Hebrew verse 1.'
    return result

def build():
    out=ROOT/'aligned';out.mkdir(exist_ok=True)
    report={'books':0,'chapters':0,'hebrewVerses':0,'kjvVerses':len(TEXT),
            'psalmSuperscriptions':len(TITLES),'splitParts':len(PARTS),
            'missing':[],'samples':{}}
    used=set()
    for code,name in BOOKS:
        source=json.loads((DATA/'sefaria'/(name.replace(' ','_')+'.json')).read_text())
        chapters=[]
        for c,vs in enumerate(source['chapters'],1):
            cv=[]
            for v,_ in enumerate(vs,1):
                record=build_verse(code,c,v)
                for ref in record['refs']:
                    used.add((code,ref['chapter'],ref['verse']))
                cv.append(record)
            chapters.append(cv)
        result={'book':name,'translation':'King James Version (1769)',
                'source':'https://ebible.org/eng-kjv/',
                'license':'Public domain','numbering':'Sefaria Hebrew verse numbers',
                'chapters':chapters}
        (out/(name.replace(' ','_')+'.json')).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')))
        report['books']+=1;report['chapters']+=len(chapters)
        report['hebrewVerses']+=sum(map(len,chapters))
        for c,v in {'Genesis':[(1,1)],'Exodus':[(20,13)],'Psalms':[(3,1),(3,2),(23,1),(51,1),(51,2),(51,3),(13,6)],'Isaiah':[(63,19)],'Joel':[(3,1),(4,1)],'Malachi':[(3,24)],'I Samuel':[(20,42),(21,1)],'Nehemiah':[(7,67),(7,68)]}.get(name,[]):
            report['samples'][f'{name} {c}:{v}']=chapters[c-1][v-1]
    report['unusedKjvVerses']=[f'{NAMES[b]} {c}:{v}' for b,c,v in TEXT if (b,c,v) not in used]
    assert not report['unusedKjvVerses'],report['unusedKjvVerses']
    assert report['books']==39 and report['chapters']==929
    (ROOT/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='samples'},indent=2))

if __name__=='__main__': build()
