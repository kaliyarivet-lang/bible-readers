#!/usr/bin/env python3
"""Build static Greek/Douay–Rheims reader assets from retained primary-source data.
Application code is MIT; underlying text/morphology/lexicon terms are in credits.
"""
from pathlib import Path
from collections import Counter, defaultdict
import json, re, shutil
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work';OUT=ROOT/'dist/data';LIC=ROOT/'dist/licenses'
OUT.mkdir(parents=True,exist_ok=True);LIC.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(p.read_text())
def write(p,value):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
inv=load(WORK/'greek/verse-inventory.json')['books']
lex=load(WORK/'lexicon/lexicon.json');lemma_index=load(WORK/'lexicon/lemma-index.json')
counts=Counter();catalog=[];missing=[];ambiguous=0
for book in inv:
 bid=book['id'];g=load(WORK/'greek/books'/(bid+'.json'));e=load(WORK/'english/aligned'/(bid+'.json'))
 assert len(g['chapters'])==len(e['chapters']),(bid,'chapter count')
 nums=[];maxima=[]
 for ci,(gc,ec) in enumerate(zip(g['chapters'],e['chapters']),1):
  gm={v['n']:v for v in gc};em={v['n']:v for v in ec};numbers=sorted(set(gm)|set(em));rows=[]
  for n in numbers:
   assert n in em,(bid,ci,n,'missing English alignment')
   greek=gm.get(n);english=em[n]
   tokens=greek['tokens'] if greek else []
   row={'n':n,'tokens':tokens,'english':{k:english[k] for k in ['text','refs','note','sourceNotes'] if k in english}}
   notes=list(greek.get('notes',[])) if greek else []
   if not greek:
    row['greekMissing']=True
    missing.append({'book':book['book'],'chapter':ci,'verse':n})
    note='This verse is present in the Douay–Rheims but is not included in the MorphGNT Greek text used here. The Catholic translation is retained.'
    notes.append({'kind':'edition-note','text':note})
   else:
    counts['greekVerses']+=1
    # Exact SBL/MorphGNT token sequence, including editorial sigla, is retained.
    assert ''.join(t['t'] for t in tokens)==greek['text'],(bid,ci,n,'Greek preservation')
   if english.get('sourceNotes'):
    notes.extend({'kind':'translation-note','text':n} if isinstance(n,str) else n for n in english['sourceNotes'])
   if notes:row['notes']=notes
   for token in tokens:
    if token['kind']!='word':continue
    counts['words']+=1
    if token.get('morph') and token.get('pos'):counts['analyzedWords']+=1
    match=lemma_index.get(token['lemma'])
    assert match,(bid,ci,n,token['lemma'],'missing lemma index')
    for key in match['keys']:assert key in lex,('missing dictionary key',key)
    token['lexicon']=match
    counts['lexiconMatchedWords']+=1
    if len(match['keys'])>1:counts['ambiguousLexicalWords']+=1
   assert row['english']['text'].strip(),(bid,ci,n,'empty English')
   rows.append(row);counts['verses']+=1
  write(OUT/'chapters'/bid/(str(ci)+'.json'),{'book':bid,'chapter':ci,'verses':rows})
  nums.append(numbers);maxima.append(max(numbers));counts['chapters']+=1
 section=g['section'];section=section.replace('Pauline Letters','Pauline Letters & Hebrews') if 'Hebrews' not in section else section
 catalog.append({'id':bid,'name':g['book'],'gr':g['greek'],'section':section,'chapters':len(g['chapters']),'verseCounts':maxima,'verseNumbers':nums})
 counts['books']+=1
counts['greekMissingVerses']=len(missing);counts['dictionaryEntries']=len(lex);counts['lemmas']=len(lemma_index)
write(OUT/'catalog.json',{'books':catalog,'totals':dict(counts)})
shards=defaultdict(dict)
for key,value in lex.items():
 m=re.match(r'^G(\d+)',key);bucket=int(m.group(1))//200 if m else 0
 shards[bucket][key]=value
for bucket,entries in shards.items():write(OUT/'lexicon'/(str(bucket)+'.json'),entries)
write(OUT/'lemma-index.json',lemma_index)
shutil.copyfile(WORK/'greek/morphology.mjs',ROOT/'dist/morphology.mjs')
# Preserve upstream notices in independently inspectable static assets.
for source,target in [
 (WORK/'greek/SBLGNT-LICENSE.txt','sblgnt-CC-BY-4.0.txt'),
 (WORK/'greek/README.md','morphgnt-attribution.md'),
 (WORK/'lexicon/dodson-license.txt','dodson-CC0.txt'),
 (WORK/'lexicon/morph-lexemes-readme.md','morphological-lexicon-attribution.md')]:
 if source.exists():shutil.copyfile(source,LIC/target)
for source in (WORK/'english').glob('*license*'):
 if source.is_file():shutil.copyfile(source,LIC/source.name)
meta=load(WORK/'greek/source-snapshot.json');lex_credits=load(WORK/'lexicon/credits.json')
english_credits=load(WORK/'english/credits.json') if (WORK/'english/credits.json').exists() else load(WORK/'english/metadata.json')
credits={
 'application':'Koine New Testament Reader',
 'greek':{'name':'SBLGNT — MorphGNT edition (6.12)','editor':'Michael W. Holmes','copyright':meta['copyright'],'license':'CC BY 4.0','licenseUrl':'https://creativecommons.org/licenses/by/4.0/','sourceUrl':'https://github.com/Faithlife/SBLGNT','notice':'Uses the fully parsed MorphGNT 6.12 distribution of SBLGNT, not the latest unparsed SBLGNT text. The current SBLGNT 1.2 adds John 7:53–8:11, which is absent from this MorphGNT distribution. Freely licensed Greek critical edition; copyright and license notices are retained. Greek editorial comparison sigla are optional in the reading interface. Double brackets are retained.'},
 'morphology':{'name':'MorphGNT: SBLGNT Edition','attribution':meta['morphologyAttribution'],'license':'CC BY-SA 3.0','licenseUrl':'https://creativecommons.org/licenses/by-sa/3.0/','sourceUrl':'https://github.com/morphgnt/sblgnt','commit':meta['commit'],'changes':'Original rows converted to word/punctuation tokens; original printed token sequence retained. Lemmas linked to lexical entries without invented inflectional parsing.'},
 'english':english_credits,
 'lexicon':lex_credits,
 'coverage':dict(counts),
 'greekMissingVerseRecords':missing,
 'combinedDataLicense':'CC BY-SA 3.0 where MorphGNT morphology or lexical mapping is used. Underlying SBLGNT text remains CC BY 4.0; public-domain English and Dodson entries retain their original status.',
 'editorialNotes':['The English is a Catholic translation of the Latin Vulgate, not an interlinear translation of this Greek edition.','Greek and Catholic verse divisions differ; reference labels and source notes identify adjusted pairings.','No Greek text or grammatical parse is fabricated for a verse absent from the chosen Greek source.','Dictionary senses may not be the exact contextual translation. Ambiguous lexical homographs preserve the source alternatives.','Greek lemmas are dictionary forms, not Semitic-style bi- or triliteral roots.']
}
write(OUT/'credits.json',credits)
write(OUT/'coverage.json',{'totals':dict(counts),'greekMissing':missing,'lexiconCoverage':load(WORK/'lexicon/coverage.json')})
print(json.dumps(dict(counts),ensure_ascii=False))
