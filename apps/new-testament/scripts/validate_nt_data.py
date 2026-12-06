#!/usr/bin/env python3
"""Full-corpus identity, translation integrity and lexical-reference gates."""
from pathlib import Path
from collections import Counter
import json,re
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'dist/data';WORK=ROOT/'data-work'
def load(p):return json.loads(p.read_text())
cat=load(DATA/'catalog.json');counts=Counter();shards={}
for meta in cat['books']:
 bid=meta['id'];gb=load(WORK/'greek/books'/(bid+'.json'));aligned=load(WORK/'english/aligned'/(bid+'.json'))
 original=load(WORK/'english/books'/(bid+'.json'))
 expected_english=[];actual_english=[]
 for ci in range(1,meta['chapters']+1):
  chapter=load(DATA/'chapters'/bid/(str(ci)+'.json'))
  gm={v['n']:v for v in gb['chapters'][ci-1]};em={v['n']:v for v in aligned['chapters'][ci-1]}
  assert [v['n'] for v in chapter['verses']]==meta['verseNumbers'][ci-1]
  for row in chapter['verses']:
   n=row['n'];counts['verses']+=1;actual_english.append(row['english']['text']);expected_english.append(em[n]['text'])
   assert row['english']['text']==em[n]['text'],(bid,ci,n,'English changed')
   if n in gm:
    assert ''.join(t['t'] for t in row['tokens'])==gm[n]['text'],(bid,ci,n,'Greek text changed')
    a=[t for t in row['tokens'] if t['kind']=='word'];b=[t for t in gm[n]['tokens'] if t['kind']=='word'];assert len(a)==len(b)
    for new,old in zip(a,b):
     for field in ['t','lemma','pos','morph','normalized','id']:assert new[field]==old[field],(bid,ci,n,field)
    counts['greekVerses']+=1
   else:
    assert row.get('greekMissing') and not row['tokens'] and row.get('notes'),(bid,ci,n,'unlabeled absent Greek')
    counts['greekMissingVerses']+=1
   for token in row['tokens']:
    if token['kind']!='word':continue
    counts['words']+=1
    assert token.get('morph') and token.get('pos')
    counts['analyzedWords']+=1
    assert token['lexicon']['keys']
    for key in token['lexicon']['keys']:
     m=re.match(r'^G(\d+)',key);bucket=int(m.group(1))//200 if m else 0
     if bucket not in shards:shards[bucket]=load(DATA/'lexicon'/(str(bucket)+'.json'))
     assert key in shards[bucket],(bid,ci,n,key,'missing lexical key')
     assert shards[bucket][key].get('gloss') or shards[bucket][key].get('definition')
    counts['lexiconMatchedWords']+=1
  counts['chapters']+=1
 assert ' '.join(actual_english)==' '.join(expected_english),(bid,'aligned English sequence')
 # Source parsing/aligner checks original wording; normalize only layout whitespace here.
 def plain_original():
  for ch in original['chapters']:
   if isinstance(ch,dict):items=ch.get('verses',[])
   else:items=ch
   for verse in items:
    if isinstance(verse,str):yield verse
    else:yield verse['text']
 normalized=lambda x:' '.join(x.split())
 # Alignment may move a verse at a chapter boundary but must retain complete book sequence.
 assert normalized(' '.join(actual_english))==normalized(' '.join(plain_original())),(bid,'whole English book wording not preserved')
 counts['books']+=1
for field,value in counts.items():assert cat['totals'][field]==value,(field,cat['totals'][field],value)
assert counts['books']==27 and counts['chapters']==260
assert counts['words']==137554 and counts['greekVerses']==7927
mark=load(DATA/'chapters/mark/16.json')['verses'];assert next(v for v in mark if v['n']==8).get('notes')
assert '⟦' in ''.join(t['t'] for v in mark for t in v['tokens'])
for n in [1,11]:assert next(v for v in load(DATA/'chapters/john/8.json')['verses'] if v['n']==n)['greekMissing']
for n in [25,26,27]:assert next(v for v in load(DATA/'chapters/romans/16.json')['verses'] if v['n']==n)['greekMissing']
print('Complete NT validation passed:',json.dumps(dict(counts)))
