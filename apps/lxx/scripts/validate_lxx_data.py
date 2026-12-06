#!/usr/bin/env python3
"""Check the entire served corpus, source preservation, links and provenance."""
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path
from greek_build import ROOT, WORK, parse_usfm, dump

def main():
    dist=ROOT/'dist';data=dist/'data';catalog=json.loads((data/'catalog.json').read_text())
    coverage=json.loads((data/'coverage.json').read_text())
    assert len(catalog['books'])==52
    allentries={}
    for p in (data/'lexicon').glob('*.json'):
        entries=json.loads(p.read_text());assert not (allentries.keys()&entries.keys()),p
        allentries.update(entries)
    ids=set();counts=collections.Counter();sources=collections.Counter();source_note_count=0
    usfm={re.search(r'\\id\s+(\S+)',p.read_text()).group(1).lower():p for p in (WORK/'brenton-usfm').glob('*.usfm')}
    for book in catalog['books']:
        bid=book['id'];_,original=parse_usfm(usfm[bid]);en=json.loads((ROOT/'data-work/english/aligned'/f'{bid}.json').read_text())
        assert len(original)==book['chapters']==len(book['verseNumbers'])
        for n,sourcech in enumerate(original,1):
            chapter=json.loads((data/'chapters'/bid/f'{n}.json').read_text())
            assert chapter['book']==bid and chapter['chapter']==n
            assert [v['n'] for v in chapter['verses']]==book['verseNumbers'][n-1]
            assert len(chapter['verses'])==book['verseCounts'][n-1]
            orig={v['n']:v for v in sourcech['verses']};english={v['n']:v for v in en['chapters'][n-1]}
            found=[]
            for verse in chapter['verses']:
                vn=verse['n'];assert isinstance(vn,str)
                tokens=verse['tokens'];text=''.join(t['t'] for t in tokens)
                assert '\\' not in text,(bid,n,vn,'unparsed USFM')
                if vn in orig:
                    assert text==orig[vn]['greekText'],(bid,n,vn,'Greek changed')
                    found.append(vn);counts['greekVerses']+=1
                elif vn=='intro':
                    assert bid=='lam' and n==1
                    assert text==sourcech['introductionGreek'];counts['unnumberedIntroductions']+=1
                elif verse.get('noteOnly'):
                    assert (bid,n,vn)==('pro',30,'1');assert not tokens;counts['noteOnlyRows']+=1
                else:
                    assert bid=='1sa' and n==17 and 12<=int(vn)<=31
                    assert not tokens and verse['english']['text'];counts['greekMissingVerses']+=1
                if vn in english:
                    e=english[vn]
                    assert verse['english']['text']==e['text'],(bid,n,vn,'English changed')
                    assert verse['english']['refs']==e['refs']
                    for note in e.get('sourceNotes',[]):
                        assert note in verse.get('notes',[]),(bid,n,vn,'Lost English note')
                        source_note_count+=1
                    if e['text']:counts['englishVerses']+=1
                for t in tokens:
                    if t['kind']!='word':continue
                    assert t['id'] not in ids,(bid,n,vn,'duplicate word id');ids.add(t['id'])
                    assert t['analysisKey'] in chapter['analysisIndex']
                    a=chapter['analysisIndex'][t['analysisKey']]
                    complete=a.get('analyses',[]);hints=a.get('analysisHints',[])
                    counts['words']+=1
                    if complete:
                        counts['analyzedWords']+=1
                        if len(complete)>1:counts['ambiguousAnalysisWords']+=1
                        if any(x['source']=='MorphGNT' for x in complete):counts['morphGntMatchedWords']+=1
                    elif hints:counts['hintOnlyWords']+=1
                    else:counts['unavailableAnalysisWords']+=1
                    for x in complete:
                        assert x['source'] in {'MorphGNT','Morpheus'}
                        assert x.get('sourceRef') and x.get('lemma')
                        sources[x['source']]+=1
                        for other in x.get('alsoAttestedBy',[]):assert other['source'] in {'MorphGNT','Morpheus'}
                    for x in hints:assert x['source']=='Morpheus hint'
                    links=a['lexicon'];keys=links['keys']
                    assert len(keys)==len(set(keys))
                    for k in keys:assert k in allentries,(bid,n,vn,k)
                    for x in complete+hints:
                        for k in x.get('lexicon',{}).get('keys',[]):assert k in allentries
                    if keys:
                        counts['lexiconMatchedWords']+=1
                        counts['candidateLexiconMatchedWords' if complete else 'hintLexiconMatchedWords']+=1
                    if len(keys)>1:counts['ambiguousLexicalWords']+=1
                counts['verses']+=1
            assert found==list(orig),(bid,n,'Lost or reordered Greek verse')
            counts['chapters']+=1
    for key,value in counts.items():
        assert value==catalog['totals'][key]==coverage['totals'][key],(key,value,catalog['totals'].get(key))
    assert counts['chapters']==1104 and counts['greekVerses']==28597
    assert counts['greekMissingVerses']==20 and counts['noteOnlyRows']==1
    assert source_note_count==2746,source_note_count
    for row in json.loads((WORK/'source-hashes.json').read_text()):
        p=ROOT/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],p
        if 'lxx-morph/' in row['path']:
            assert row['path'].endswith(('.worklist.jsonl','.resolved.jsonl')),row['path']
    script="""
import assert from 'node:assert/strict';
import {parseMorph} from './dist/morphology.mjs';
let a=parseMorph({pos:'V-',morph:'3AAI-S--',source:'MorphGNT'});
assert.equal(a.tense,'aorist');assert.equal(a.voice,'active');assert.equal(a.mood,'indicative');assert.equal(a.person,'third person');assert.equal(a.number,'singular');
a=parseMorph({pos:'noun',morph:'fem dat sg',source:'Morpheus'});
assert.equal(a.case,'dative');assert.equal(a.gender,'feminine');assert.equal(a.number,'singular');
a=parseMorph({pos:'noun',morph:'masc/neut nom/voc/acc dual',source:'Morpheus'});
assert.equal(a.case,'nominative / vocative / accusative');assert.equal(a.number,'dual');assert.equal(a.gender,'masculine / neuter');
a=parseMorph({pos:'verb',morph:'imperf ind mp 3rd sg',source:'Morpheus'});assert.equal(a.voice,'middle / passive');
a=parseMorph({pos:'participle',morph:'pres part act masc nom sg',source:'Morpheus'});assert.ok(a.isParticiple);assert.equal(a.partOfSpeech,'verb');
a=parseMorph({pos:'preposition',morph:'',source:'Morpheus'});assert.ok(a.hasAnalysis);assert.equal(a.features.length,0);
a=parseMorph({analyses:[]});assert.equal(a.hasAnalysis,false);
console.log('Morphology decoder checks passed.');
"""
    result=subprocess.run(['node','--input-type=module','-e',script],cwd=ROOT,text=True,capture_output=True)
    assert result.returncode==0,result.stderr
    report={'result':'passed','books':52,'totalsChecked':dict(counts),'sourceNotesPreserved':source_note_count,
            'dictionaryEntriesValidated':len(allentries),'uniqueWordIds':len(ids),
            'checks':['All Greek source verses and the Lamentations introduction reproduced exactly after whitespace normalization, including paragraph continuations.',
                      'Every aligned English row, source reference and all 2,746 source notes retained.',
                      'Every chapter and string verse label matches the catalog.',
                      'All word ids unique; every analysis reference and dictionary key resolves.',
                      'Only independent pre-disambiguation Morpheus inputs and pinned MorphGNT inputs used.',
                      'All recorded source hashes unchanged.',
                      'MorphGNT and Morpheus parsing decoder checked against representative finite, nominal, ambiguous and uninflected forms.'],
            'knownEditionGaps':{'englishOnlyVerses':20,'location':'1 Samuel 17:12–31','sourceNumberingNotice':'Proverbs 30'},
            'dataBytes':sum(p.stat().st_size for p in data.rglob('*') if p.is_file())}
    dump(data/'validation-report.json',report,True)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
