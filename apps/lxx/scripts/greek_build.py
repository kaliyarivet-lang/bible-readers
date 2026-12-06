#!/usr/bin/env python3
"""Build the Brenton Greek corpus and conservative, independently sourced forms.

The displayed scripture comes only from the public-domain eBible Brenton USFM.
Morpheus analyses come only from the worklist/resolved intermediates, BEFORE
Open Scriptorium's disambiguation, lexical corrections and CATSS overlay.
The incomplete `morpheus_hint` records are kept separate from full candidates.
MorphGNT exact-form attestations are listed first, without claiming that their
New Testament grammatical role is necessarily the role of this LXX occurrence.
"""
from __future__ import annotations
import collections
import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'data-work/greek'
USFM = WORK / 'brenton-usfm'
MORPHEUS = WORK / 'lxx-morph/db/seeds/lxx_morph'
NT = WORK / 'morphgnt'
OUT = WORK / 'books'
APOSTROPHES = "'’ʼ᾿᾽"

# The display order follows the main groupings in a Septuagint, while retaining
# the edition's independent Susanna, Bel, Manasseh and 1 Esdras book records.
BOOKS = [
 ('GEN','Genesis','Pentateuch'),('EXO','Exodus','Pentateuch'),
 ('LEV','Leviticus','Pentateuch'),('NUM','Numbers','Pentateuch'),('DEU','Deuteronomy','Pentateuch'),
 ('JOS','Joshua','History'),('JDG','Judges','History'),('RUT','Ruth','History'),
 ('1SA','1 Samuel · 1 Kingdoms','History'),('2SA','2 Samuel · 2 Kingdoms','History'),
 ('1KI','1 Kings · 3 Kingdoms','History'),('2KI','2 Kings · 4 Kingdoms','History'),
 ('1CH','1 Chronicles','History'),('2CH','2 Chronicles','History'),
 ('1ES','1 Esdras','History'),('EZR','Ezra–Nehemiah · 2 Esdras','History'),
 ('ESG','Esther (Greek)','History'),('JDT','Judith','History'),('TOB','Tobit','History'),
 ('1MA','1 Maccabees','History'),('2MA','2 Maccabees','History'),
 ('3MA','3 Maccabees','History'),('4MA','4 Maccabees','History'),
 ('PSA','Psalms','Poetry & Wisdom'),('MAN','Prayer of Manasseh','Poetry & Wisdom'),
 ('JOB','Job','Poetry & Wisdom'),('PRO','Proverbs','Poetry & Wisdom'),
 ('ECC','Ecclesiastes','Poetry & Wisdom'),('SNG','Song of Songs','Poetry & Wisdom'),
 ('WIS','Wisdom of Solomon','Poetry & Wisdom'),('SIR','Sirach','Poetry & Wisdom'),
 ('HOS','Hosea','Prophets'),('AMO','Amos','Prophets'),('MIC','Micah','Prophets'),
 ('JOL','Joel','Prophets'),('OBA','Obadiah','Prophets'),('JON','Jonah','Prophets'),
 ('NAM','Nahum','Prophets'),('HAB','Habakkuk','Prophets'),('ZEP','Zephaniah','Prophets'),
 ('HAG','Haggai','Prophets'),('ZEC','Zechariah','Prophets'),('MAL','Malachi','Prophets'),
 ('ISA','Isaiah','Prophets'),('JER','Jeremiah','Prophets'),('BAR','Baruch','Prophets'),
 ('LAM','Lamentations','Prophets'),('LJE','Letter of Jeremiah','Prophets'),
 ('DAG','Daniel (Theodotion)','Prophets'),('SUS','Susanna (Theodotion)','Prophets'),
 ('BEL','Bel and the Dragon (Theodotion)','Prophets'),('EZK','Ezekiel','Prophets'),
]

def dump(path, data, pretty=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2 if pretty else None,
                               separators=None if pretty else (',',':'))+'\n')

def form_key(text):
    """Case, canonical Unicode, final sigma and grave/acute orthography only."""
    text = unicodedata.normalize('NFD', text.lower())
    text = text.replace('\u0300','\u0301').replace('ς','σ')
    for ch in APOSTROPHES:
        text = text.replace(ch, "'")
    return unicodedata.normalize('NFC', text)

def bare_key(text):
    return ''.join(ch for ch in unicodedata.normalize('NFD',form_key(text))
                   if unicodedata.category(ch) != 'Mn')

def display_normalized(text):
    return unicodedata.normalize('NFC',unicodedata.normalize('NFD',text.lower()).replace('\u0300','\u0301'))

def greek_letter(ch):
    return unicodedata.category(ch).startswith('L') and 'GREEK' in unicodedata.name(ch,'')

def tokenize(text):
    """Preserve every displayed character, including punctuation and spaces."""
    result=[]; i=0
    while i<len(text):
        start=i
        if greek_letter(text[i]):
            i+=1
            while i<len(text) and (greek_letter(text[i]) or unicodedata.category(text[i]).startswith('M')):
                i+=1
            if i<len(text) and text[i] in APOSTROPHES:
                i+=1
            result.append({'t':text[start:i], 'kind':'word'})
        else:
            i+=1
            while i<len(text) and not greek_letter(text[i]): i+=1
            result.append({'t':text[start:i], 'kind':'punct'})
    assert ''.join(t['t'] for t in result)==text
    return result

def identity(a):
    return a['lemma'],a['pos'],a['morph'],a['source']

def semantic_identity(a):
    """Collapse equivalent encodings; keep genuinely different possibilities."""
    posmap={'N-':'noun','V-':'verb','RA':'article','C-':'conjunction','D-':'adverb',
            'P-':'preposition','X-':'particle','A-':'adjective','I-':'interjection','participle':'verb'}
    pos=posmap.get(a['pos'],a['pos']);m=a['morph']
    if len(m)==8 and re.fullmatch(r'[A-Z1-3-]{8}',m):
        maps=[{'1':'1st','2':'2nd','3':'3rd'},
              {'P':'pres','I':'imperf','F':'fut','A':'aor','X':'perf','Y':'plup'},
              {'A':'act','M':'mid','P':'pass'},
              {'I':'ind','D':'imperat','S':'subj','O':'opt','N':'inf','P':'part'},
              {'N':'nom','G':'gen','D':'dat','A':'acc','V':'voc'},
              {'S':'sg','P':'pl'},{'M':'masc','F':'fem','N':'neut'},
              {'C':'comp','S':'superl'}]
        parts=[maps[i][c] for i,c in enumerate(m) if c in maps[i]]
    else:parts=m.split()
    return a['lemma'],pos,tuple(sorted(parts))

def collapse_equivalent(candidates):
    out={}
    for a in candidates:
        key=semantic_identity(a)
        if key not in out:out[key]=dict(a)
        else:
            prior=out[key]
            if a['source']!=prior['source']:
                other={'source':a['source'],'sourceRef':a['sourceRef'],'pos':a['pos'],'morph':a['morph']}
                prior.setdefault('alsoAttestedBy',[])
                if other not in prior['alsoAttestedBy']:prior['alsoAttestedBy'].append(other)
    return list(out.values())

def candidate(record, source, ref, hint=False):
    a={'lemma':unicodedata.normalize('NFC',record.get('lemma','')),
       'pos':record.get('pos',''), 'morph':record.get('parsing',''),
       'source':source,'sourceRef':ref}
    dialect=[x for x in ['attic','epic','ionic','doric','aeolic','homeric','poetic']
             if re.search(r'\b'+x+r'\b',record.get('dialect',''))]
    if dialect:a['dialect']=', '.join(dialect)
    alts=sorted(set(record.get('alt_lemmas',[]))-{a['lemma'],''})
    if alts:a['alternativeLemmas']=alts
    if hint:a['note']='The source preserved only its first hint, not a complete candidate list.'
    return a

def load_forms():
    full=collections.defaultdict(dict);hints=collections.defaultdict(dict)
    counts=collections.Counter(); sourcefiles=[]
    def add(target, word, a):
        if not a['lemma']:return
        key=form_key(word); ident=identity(a)
        if ident not in target[key]:target[key][ident]=a
        else:
            old=target[key][ident]
            alts=sorted(set(old.get('alternativeLemmas',[]))|set(a.get('alternativeLemmas',[])))
            if alts:old['alternativeLemmas']=alts
    ntfiles=sorted(NT.glob('*-morphgnt.txt'))
    assert len(ntfiles)==27, f'Expected 27 pinned MorphGNT files in {NT}'
    for p in ntfiles:
        sourcefiles.append(p)
        book=p.name.split('-')[1]
        for line in p.read_text().splitlines():
            refnum,pos,morph,printed,word,normalized,lemma=line.split()
            ref=f"{book} {int(refnum[2:4])}:{int(refnum[4:6])}"
            a={'lemma':lemma,'pos':pos,'morph':morph,'source':'MorphGNT','sourceRef':ref}
            add(full,word,a);counts['ntAttestations']+=1
    for p in sorted(MORPHEUS.glob('*.resolved.jsonl')):
        sourcefiles.append(p)
        for line in p.open():
            row=json.loads(line)
            for w in row['single']:
                add(full,w['word'],candidate(w['parse'],'Morpheus',row['ref']))
                counts['morpheusSingleRecords']+=1
    for p in sorted(MORPHEUS.glob('*.worklist.jsonl')):
        sourcefiles.append(p)
        for line in p.open():
            row=json.loads(line);counts['morpheusWordRecords']+=len(row['words'])
            for w in row['ambiguous']:
                for c in w['candidates']:
                    add(full,w['word'],candidate(c,'Morpheus',row['ref']))
                counts['morpheusAmbiguousRecords']+=1
            for w in row['unknown']:
                if w.get('morpheus_hint'):
                    add(hints,w['word'],candidate(w['morpheus_hint'],'Morpheus hint',row['ref'],True))
                    counts['morpheusHintRecords']+=1
                else:counts['morpheusUnanalyzedRecords']+=1
    # Prefer independently edited NT attestations for a form; retain every
    # distinct Morpheus possibility rather than assigning an LXX grammatical role.
    full={k:collapse_equivalent(sorted(v.values(),key=lambda a:(a['source']!='MorphGNT',a['lemma'],a['pos'],a['morph']))) for k,v in full.items()}
    hints={k:sorted(v.values(),key=lambda a:(a['lemma'],a['pos'],a['morph'])) for k,v in hints.items()}
    bare=collections.defaultdict(set)
    for k in full.keys()|hints.keys():bare[bare_key(k)].add(k)
    return full,hints,bare,counts,sourcefiles

def parse_usfm(path):
    chapters=[];current=None;verse=None;pending=[];intro=[]
    source=path.read_text(encoding='utf-8-sig')
    greekname=None
    for line in source.splitlines():
        line=line.strip()
        if not line:continue
        m=re.match(r'\\([a-z0-9]+)(?:\s+(.*))?$',line)
        if not m:
            if verse is not None:verse['greekText']+=' '+line
            else:raise ValueError(f'Unclassified USFM line in {path}: {line}')
            continue
        marker,body=m.group(1),(m.group(2) or '').strip()
        if marker=='h':greekname=body
        elif marker=='toc2' and not greekname:greekname=body
        elif marker=='ip':intro.append(body)
        elif marker in ('is1','s1','d'):
            if body:pending.append({'text':body,'kind':marker})
        elif marker in ('p','m','nb') and body:
            if verse is not None:verse['greekText']+=' '+body
            elif current is not None:
                current['introductionGreek']=(current.get('introductionGreek','')+' '+body).strip()
            else:intro.append(body)
        elif marker=='c':
            current={'chapter':int(body),'verses':[]};chapters.append(current);verse=None
            if intro:current['introductionGreek']=' '.join(intro);intro=[]
        elif marker=='v':
            n,_,text=body.partition(' ')
            assert current is not None
            assert not any(x['n']==n for x in current['verses']), (path,current['chapter'],n)
            verse={'n':n,'greekText':text.strip()}
            if pending:verse['headingsGreek']=pending;pending=[]
            current['verses'].append(verse)
        elif marker not in {'id','toc1','toc2','toc3','mt1','p','m','nb'}:
            raise ValueError(f'Unsupported marker {marker}: {path}')
    if pending:
        assert current
        current['headingsGreekAfter']=pending
    return greekname,chapters

def main():
    full,hints,bare,sourcecounts,files=load_forms()
    cache={};counts=collections.Counter();lemma_counts=collections.Counter();hint_counts=collections.Counter()
    books=[];perbook=[]
    def analysis_for(word):
        if word in cache:return cache[word]
        key=form_key(word); candidates=full.get(key,[]);limited=hints.get(key,[])
        method='exact-form'
        # All-capital Greek in this printed edition commonly omits accents and
        # breathings. Match all compatible forms, preserving the ambiguity.
        letters=''.join(ch for ch in word if greek_letter(ch))
        if not candidates and not limited and len(letters)>1 and letters==letters.upper():
            keys=sorted(bare.get(bare_key(key),[]));c={};h={}
            for k in keys:
                for a in full.get(k,[]):c[identity(a)]=a
                for a in hints.get(k,[]):h[identity(a)]=a
            candidates=sorted(c.values(),key=lambda a:(a['source']!='MorphGNT',a['lemma'],a['morph']))
            limited=list(h.values());method='all-capitals-form'
        data={'analyses':candidates}
        if limited:data['analysisHints']=limited
        lemmas={a['lemma'] for a in candidates}
        data['lemma']=next(iter(lemmas)) if len(lemmas)==1 else ''
        data['pos']=candidates[0]['pos'] if len(candidates)==1 else ''
        data['morph']=candidates[0]['morph'] if len(candidates)==1 else ''
        data['matchMethod']=method
        data['confidence']='possible' if candidates else 'limited' if limited else 'unavailable'
        cache[word]=data
        return data
    usfm_by_id={re.search(r'\\id\s+(\S+)',p.read_text()).group(1):p for p in USFM.glob('*.usfm')}
    assert set(usfm_by_id)=={b[0] for b in BOOKS},set(usfm_by_id)^{b[0] for b in BOOKS}
    for usfm_id,name,section in BOOKS:
        path=usfm_by_id[usfm_id];gr,chapters=parse_usfm(path);bid=usfm_id.lower();bc=collections.Counter()
        for ch in chapters:
            ch['book']=bid
            for verse in ch['verses']:
                verse['tokens']=tokenize(verse['greekText']);n=0
                for t in verse['tokens']:
                    if t['kind']!='word':continue
                    n+=1;t['id']=f"{bid}-{ch['chapter']}-{verse['n']}-{n}"
                    t.update(analysis_for(t['t']));t['normalized']=display_normalized(t['t'])
                    bc['words']+=1
                    if t['analyses']:
                        bc['analyzedWords']+=1
                        if len(t['analyses'])>1:bc['ambiguousAnalysisWords']+=1
                        if any(a['source']=='MorphGNT' for a in t['analyses']):bc['morphGntMatchedWords']+=1
                        for lemma in {a['lemma'] for a in t['analyses']}:lemma_counts[lemma]+=1
                    elif t.get('analysisHints'):bc['hintOnlyWords']+=1
                    else:bc['unavailableAnalysisWords']+=1
                    for a in t.get('analysisHints',[]):hint_counts[a['lemma']]+=1
                    for a in t['analyses']+t.get('analysisHints',[]):
                        for lemma in a.get('alternativeLemmas',[]):hint_counts[lemma]+=1
                    if t['matchMethod']!='exact-form':bc['allCapsMatchedWords']+=1
                bc['greekVerses']+=1
            bc['chapters']+=1
        meta={'id':bid,'usfmId':usfm_id,'name':name,'gr':gr,'section':section,
              'chapters':len(chapters),'verseCounts':[len(c['verses']) for c in chapters],
              'verseNumbers':[[v['n'] for v in c['verses']] for c in chapters]}
        notes=[]
        if bid=='ezr':notes.append('This edition combines Ezra and Nehemiah as 2 Esdras: chapters 1–10 are Ezra, 11–23 are Nehemiah.')
        if bid in {'dag','sus','bel'}:notes.append('Brenton prints the Theodotion tradition here; this is not a parallel Old Greek Daniel edition.')
        if bid=='psa':notes.append('Uses Septuagint psalm and verse numbering, including Psalm 151.')
        if bid=='sir':notes.append('Chapter 1 begins with the translator’s prologue at source labels 1–1g; the first saying is 1h.')
        if bid=='esg':notes.append('Greek additions retain the source’s lettered verse labels. Chapter 1 begins with Mordecai’s dream.')
        if notes:meta['notes']=notes;meta['note']=' '.join(notes)
        aliases={
          '1sa':['1 Samuel','First Samuel','1 Kingdoms','1 Kings LXX'],
          '2sa':['2 Samuel','Second Samuel','2 Kingdoms','2 Kings LXX'],
          '1ki':['1 Kings','First Kings','3 Kingdoms','3 Kings LXX'],
          '2ki':['2 Kings','Second Kings','4 Kingdoms','4 Kings LXX'],
          '1ch':['1 Chronicles','Paralipomenon 1'], '2ch':['2 Chronicles','Paralipomenon 2'],
          'ezr':['Ezra','Nehemiah','2 Esdras','Esdras B','Esdras Beta'],
          '1es':['1 Esdras','Esdras A','Esdras Alpha'],
          'esg':['Esther','Greek Esther','Additions to Esther'],
          'dag':['Daniel','Daniel Greek','Theodotion Daniel'],
          'sng':['Song of Solomon','Canticles','Song of Songs'],
          'sir':['Ecclesiasticus','Ben Sira','Sirach'],
          'wis':['Wisdom','Wisdom of Solomon'],
          'psa':['Psalm','Psalms','Psalter'],
          'man':['Manasseh','Prayer of Manasses'],
          'lje':['Epistle of Jeremiah','Letter of Jeremiah','Epistle of Jeremy'],
          'sus':['Susanna','Susannah'], 'bel':['Bel','Bel and the Dragon'],
          'isa':['Esaias'], 'jer':['Jeremias'], 'ezk':['Jezekiel'],
          'hos':['Osee'], 'amo':['Amos'], 'jol':['Joel'], 'oba':['Obdias'],
          'jon':['Jonas'], 'mic':['Michaeas'], 'nam':['Naum'], 'hab':['Ambacum'],
          'zep':['Sophonias'], 'hag':['Aggaeus'], 'zec':['Zacharias'], 'mal':['Malachias'],
        }.get(bid,[])
        meta['aliases']=list(dict.fromkeys([usfm_id,bid,name,*aliases]))
        if bid=='ezr':meta['aliasChapterOffsets']={'Nehemiah':10,'Ezra':0}
        dump(OUT/(bid+'.json'),{**meta,'chapterData':chapters})
        books.append(meta);perbook.append({'id':bid,**bc});counts.update(bc)
    inventory={lemma:{'wordOccurrences':lemma_counts[lemma],'hintOccurrences':hint_counts[lemma]}
               for lemma in sorted(lemma_counts.keys()|hint_counts.keys())}
    dump(WORK/'lemma-inventory.json',inventory)
    dump(WORK/'lexicon-inventory.json',{
        'lemmas':[{'lemma':lemma,'count':count} for lemma,count in sorted(lemma_counts.items())],
        'hintLemmas':[{'lemma':lemma,'count':count} for lemma,count in sorted(hint_counts.items())]
    })
    dump(WORK/'catalog.json',{'books':books,'totals':{'books':len(books),**counts}},True)
    dump(WORK/'coverage.json',{'totals':dict(counts),'sourceRecords':dict(sourcecounts),'books':perbook},True)
    sourcefiles=[WORK/'grcbrent_usfm.zip',*usfm_by_id.values(),*files]
    dump(WORK/'source-hashes.json',[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sourcefiles],True)
    print(json.dumps({'totals':dict(counts),'lemmas':len(inventory),'forms':len(full),'hintForms':len(hints)},indent=2))

if __name__=='__main__':main()
