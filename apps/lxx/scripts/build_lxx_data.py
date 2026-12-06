#!/usr/bin/env python3
"""Integrate checked Brenton Greek/English and independently licensed word data.

Run greek_build.py, english_build.py, english_align.py and lexicon_build.py first.
The served chapters contain their own compact analysis dictionary; the browser
hydrates word tokens from chapter.analysisIndex[token.analysisKey].
"""
from __future__ import annotations
import collections
import copy
import hashlib
import json
import shutil
from pathlib import Path
from greek_build import ROOT, WORK, dump, form_key, display_normalized, tokenize, load_forms

OUT=ROOT/'dist/data'
LEX=ROOT/'data-work/lexicon/compiled'
EN=ROOT/'data-work/english/aligned'

def intro_tokens(text,bid,ch,full,hints):
    out=tokenize(text);wi=0
    for t in out:
        if t['kind']!='word':continue
        wi+=1;key=form_key(t['t']);a=full.get(key,[]);h=hints.get(key,[])
        lemmas={x['lemma'] for x in a}
        t.update(id=f'{bid}-{ch}-intro-{wi}',analyses=a,
                 lemma=next(iter(lemmas)) if len(lemmas)==1 else '',
                 pos=a[0]['pos'] if len(a)==1 else '',morph=a[0]['morph'] if len(a)==1 else '',
                 normalized=display_normalized(t['t']),matchMethod='exact-form',
                 confidence='possible' if a else 'limited' if h else 'unavailable')
        if h:t['analysisHints']=h
    return out

def main():
    lexicon=json.loads((LEX/'lemma-index.json').read_text())
    greek_catalog=json.loads((WORK/'catalog.json').read_text())
    original_coverage=json.loads((WORK/'coverage.json').read_text())
    full,hints,_,_,_=load_forms()
    OUT.mkdir(parents=True,exist_ok=True)
    chapterdir=OUT/'chapters'
    if chapterdir.exists():shutil.rmtree(chapterdir)
    chapterdir.mkdir()
    lexout=OUT/'lexicon'
    if lexout.exists():shutil.rmtree(lexout)
    shutil.copytree(LEX/'shards',lexout)
    shutil.copyfile(LEX/'lemma-index.json',OUT/'lemma-index.json')
    totals=collections.Counter();books=[];coverage=[];missing=[];lexcache={}

    def lexical_links(t):
        candidates=t.get('analyses',[])
        candidate_lemmas=list(dict.fromkeys(a['lemma'] for a in candidates if a.get('lemma')))
        fallback=not candidate_lemmas
        if fallback:
            candidate_lemmas=list(dict.fromkeys(
                lemma for a in t.get('analysisHints',[])
                for lemma in [a.get('lemma'),*a.get('alternativeLemmas',[])] if lemma))
        cachekey=(tuple(candidate_lemmas),fallback)
        if cachekey in lexcache:return lexcache[cachekey]
        keys=[];matches=[]
        for lemma in candidate_lemmas:
            link=lexicon.get(lemma,{})
            if link.get('keys'):
                # Per-lemma provenance and detailed matching notes live in the
                # shared lemma-index; do not repeat those paragraphs per word.
                matches.append({'lemma':lemma,'keys':link['keys']})
                for key in link['keys']:
                    if key not in keys:keys.append(key)
        link={'keys':keys,'lemmaLinks':matches}
        if fallback and keys:
            link['note']='These dictionary entries follow limited source hints. A complete grammatical analysis is unavailable, and the intended dictionary form has not been verified in context.'
        lexcache[cachekey]=link
        return link

    for meta in greek_catalog['books']:
        bid=meta['id'];g=json.loads((WORK/'books'/f'{bid}.json').read_text())
        e=json.loads((EN/f'{bid}.json').read_text());bc=collections.Counter()
        assert len(g['chapterData'])==len(e['chapters'])==meta['chapters']
        book=copy.deepcopy(meta)
        notes=list(dict.fromkeys([*g.get('notes',[]),*e.get('notes',[])]))
        if notes:book['notes']=notes;book['note']=' '.join(notes)
        book['verseNumbers']=[];book['verseCounts']=[]
        for i,(gc,ec) in enumerate(zip(g['chapterData'],e['chapters']),1):
            greek={v['n']:v for v in gc['verses']}
            assert [v['n'] for v in ec if v['n'] in greek]==list(greek),(bid,i,'verse ordering')
            chapter={'book':bid,'chapter':i,'verses':[],'analysisIndex':{}}
            englishmeta=e.get('chapterMeta',{}).get(str(i),{})
            if gc.get('introductionGreek') or englishmeta.get('intro'):
                text=gc.get('introductionGreek','')
                intro={'n':'intro','nLabel':'Introduction','greekText':text,
                       'tokens':intro_tokens(text,bid,i,full,hints),
                       'english':{'text':' '.join(englishmeta.get('intro',[])),
                                  'refs':[{'book':e['book'],'chapter':i,'verse':'Introduction'}]},
                       'notes':['This unnumbered preface is printed before the first verse in the Brenton edition.']}
                chapter['verses'].append(intro);bc['unnumberedIntroductions']+=1
            for en in ec:
                n=en['n'];gv=greek.get(n)
                v={'n':n,'tokens':gv['tokens'] if gv else [],
                   'english':{k:en[k] for k in ['text','refs','note'] if k in en}}
                if gv:v['greekText']=gv['greekText'];bc['greekVerses']+=1
                if en.get('text'):bc['englishVerses']+=1
                for k in ['noteOnly','nLabel','prologue','heading','segments']:
                    if k in en:v[k]=en[k]
                vn=list(en.get('sourceNotes',[]))
                if en.get('noteOnly'):
                    bc['noteOnlyRows']+=1
                    if en.get('note'):vn.insert(0,en['note'])
                if not gv and not en.get('noteOnly'):
                    bc['greekMissingVerses']+=1
                    missing.append({'book':bid,'chapter':i,'verse':n,'note':en.get('note','')})
                if gv and gv.get('headingsGreek'):
                    v['headingsGreek']=gv['headingsGreek']
                    vn.extend(h['text'] for h in gv['headingsGreek'] if h['text'])
                if vn:v['notes']=list(dict.fromkeys(vn))
                chapter['verses'].append(v)
            if englishmeta.get('headings'):chapter['headingsEnglish']=englishmeta['headings']
            serialized={}
            for v in chapter['verses']:
                bc['verses']+=1
                if v.get('greekText') is not None:
                    assert ''.join(t['t'] for t in v['tokens'])==v['greekText']
                # The exact Greek is already present in the token sequence.
                # Keep the source comparison above, but avoid a second copy
                # of every verse in the published payload.
                v.pop('greekText',None)
                for t in v['tokens']:
                    if t['kind']!='word':continue
                    bc['words']+=1
                    if t.get('analyses'):
                        bc['analyzedWords']+=1
                        if len(t['analyses'])>1:bc['ambiguousAnalysisWords']+=1
                        if any(a['source']=='MorphGNT' for a in t['analyses']):bc['morphGntMatchedWords']+=1
                    elif t.get('analysisHints'):bc['hintOnlyWords']+=1
                    else:bc['unavailableAnalysisWords']+=1
                    link=lexical_links(t)
                    if link['keys']:
                        bc['lexiconMatchedWords']+=1
                        if t.get('analyses'):bc['candidateLexiconMatchedWords']+=1
                        else:bc['hintLexiconMatchedWords']+=1
                    if len(link['keys'])>1:bc['ambiguousLexicalWords']+=1
                    # Runtime words stay small. The complete per-form analyses
                    # and provenance appear once per chapter, not once per word.
                    descriptor={k:t[k] for k in ['analyses','analysisHints','lemma','pos','morph','matchMethod','confidence'] if k in t}
                    descriptor=copy.deepcopy(descriptor)
                    descriptor['lexicon']=link
                    if descriptor.get('analyses'):
                        descriptor['analysisNote']='Possible forms; not verified in this verse.'
                    if descriptor.get('matchMethod')=='all-capitals-form':
                        descriptor['analysisNote']='This capitalized source form was matched without its diacritics. The possible analyses require contextual checking.'
                    for group in ['analyses','analysisHints']:
                        for a in descriptor.get(group,[]):
                            # The interface already labels the whole hints
                            # disclosure; retain their source without repeating
                            # the same explanatory sentence for every form.
                            if group=='analysisHints':a.pop('note',None)
                            if a.get('alsoAttestedBy'):
                                a['alsoAttestedBy']=[{k:v for k,v in other.items() if k in ('source','sourceRef')} for other in a['alsoAttestedBy']]
                    raw=json.dumps(descriptor,ensure_ascii=False,separators=(',',':'))
                    aid=serialized.get(raw)
                    if aid is None:
                        aid=f'a{len(serialized)+1}';serialized[raw]=aid
                        chapter['analysisIndex'][aid]=descriptor
                    small={'t':t['t'],'kind':'word','id':t['id'],'analysisKey':aid}
                    normalized=display_normalized(t['t'])
                    if normalized!=t['t']:small['normalized']=normalized
                    t.clear();t.update(small)
            book['verseNumbers'].append([v['n'] for v in chapter['verses']])
            book['verseCounts'].append(len(chapter['verses']))
            dump(chapterdir/bid/f'{i}.json',chapter)
            bc['chapters']+=1
        books.append(book);coverage.append({'id':bid,**bc});totals.update(bc)
    totals['books']=len(books)
    lexcoverage=json.loads((LEX/'coverage.json').read_text())
    totals['dictionaryEntries']=sum(len(json.loads(p.read_text())) for p in lexout.glob('*.json'))
    totals['lemmas']=len(lexicon)
    catalog={'books':books,'totals':dict(totals)}
    dump(OUT/'catalog.json',catalog)
    cov={'totals':dict(totals),'books':coverage,'greekMissingVerseRecords':missing,
         'morphologyMethod':'Exact normalized word-form candidates from MorphGNT and pre-disambiguation Perseus Morpheus records. No contextual assignment is claimed. Incomplete source hints are separate.',
         'sourceMorphologyRecords':original_coverage['sourceRecords'],
         'dictionary':lexcoverage,
         'notes':['Words in the unnumbered Lamentations introduction are included in runtime word totals. Numbered Greek source verses remain 28,597.',
                  'A complete candidate record is not a guarantee that every possible historical Greek form is present or that the proposed analysis is correct in this verse.']}
    dump(OUT/'coverage.json',cov,True)
    encredits=json.loads((ROOT/'data-work/english/credits.json').read_text())
    lexc=json.loads((LEX/'credits.json').read_text())
    credits={
      'application':'Septuagint Reader',
      'greek':{
        'name':'Brenton Greek Septuagint with Apocrypha','compiler':'Sir Lancelot C. L. Brenton',
        'sourceUrl':'https://ebible.org/details.php?id=grcbrent',
        'copyrightUrl':'https://ebible.org/grcbrent/copyright.htm',
        'downloadUrl':'https://harmony.cx/Scriptures/grcbrent_usfm.zip',
        'license':'Public domain','archiveSha256':hashlib.sha256((WORK/'grcbrent_usfm.zip').read_bytes()).hexdigest(),
        'changes':'USFM structure and whitespace converted to reading records. Greek words and punctuation retained, including paragraph continuations, lettered verse labels and the Lamentations preface. No Greek text from CATSS or the Rahlfs transcription is displayed.',
        'editionNotes':['Ezra and Nehemiah remain together as 2 Esdras in 23 chapters.',
                        'Daniel, Susanna and Bel follow the Theodotion tradition printed by Brenton.',
                        'Psalm 151 and 1–4 Maccabees are included. The edition does not include Psalms of Solomon or a separate complete Odes collection.',
                        'Source typography and occasional transcription peculiarities are preserved; this is a reading edition, not a new critical text.']},
      'english':encredits,
      'morphology':{
        'method':'Possible analyses matched by word form, not contextual parsing of the Septuagint.',
        'sources':[
          {'name':'MorphGNT: SBLGNT Edition 6.12','sourceUrl':'https://github.com/morphgnt/sblgnt',
           'commit':'aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d','license':'CC BY-SA 3.0',
           'licenseUrl':'https://creativecommons.org/licenses/by-sa/3.0/',
           'attribution':'Tauber, J. K., ed. (2017) MorphGNT: SBLGNT Edition. Version 6.12. DOI 10.5281/zenodo.376200.',
           'changes':'Distinct grammatical analyses of exact normalized surface forms extracted as attested possibilities. NT verse references preserve provenance; no New Testament verse text is displayed.'},
          {'name':'Perseus Morpheus raw analyses archived by Open Scriptorium',
           'sourceUrl':'https://github.com/OpenScriptorium/lxx-morph',
           'mirrorUrl':'https://git.sr.ht/~sethkush/lxx-morph',
           'commit':'0a23df295de5e5710724c8b6e84edf99e89348aa',
           'license':'CC BY 4.0 for Open Scriptorium morphology data',
           'licenseUrl':'https://creativecommons.org/licenses/by/4.0/',
           'attribution':'Raw LXX morphology data by Seth Kushniryk, Open Scriptorium, generated with Perseus Morpheus. Perseus Morpheus: Tufts University / Perseus Digital Library, CC BY-SA 3.0 US.',
           'parserSourceUrl':'https://github.com/PerseusDL/morpheus',
           'parserLicenseUrl':'https://creativecommons.org/licenses/by-sa/3.0/us/',
           'changes':'Only *.worklist.jsonl candidate arrays and *.resolved.jsonl single-candidate records are used. The truncated morpheus_hint records appear separately. No finalized JSON analyses, AI disambiguation, lexical correction passes or CATSS overlay corrections are imported. Matching case, Unicode normalization, grave/acute accent and apostrophe typography is normalized; all-capital forms have an explicitly marked diacritic-insensitive fallback.'}],
        'limitations':['Automatic Morpheus candidates may include archaic or dialectal forms and parsing errors.',
                       'MorphGNT proves a form was analyzed that way in its NT context, not that the same role applies in this LXX verse.',
                       'Equivalent analyses from the two sources are combined with both provenance records retained.',
                       'Some forms have only a limited hint or no independent analysis; the interface identifies these gaps.']},
      'lexicon':lexc,
      'coverage':dict(totals),
      'greekMissingVerseRecords':missing,
      'combinedDataLicense':'CC BY-SA 4.0 for the combined data adaptation and dictionary mapping. The public-domain scriptures and all individually attributed source components retain their original terms.',
      'editorialNotes':['Greek headwords identify dictionary forms; no Semitic-style consonantal roots are invented.',
                        'English and Greek lettered verse labels are preserved. Sirach 7 clause alignment and the English-only 1 Samuel 17 appendix are documented in their reading rows.',
                        'No external text or morphology service is required at runtime.']
    }
    dump(OUT/'credits.json',credits,True)
    for filename in ['alignment-report.json','validation-report.json']:
        src=ROOT/'data-work/english'/filename
        if src.exists():shutil.copyfile(src,OUT/('english-'+filename))
    shutil.copyfile(WORK/'source-hashes.json',OUT/'greek-source-hashes.json')
    licensepath=ROOT/'dist/licenses';licensepath.mkdir(exist_ok=True)
    (licensepath/'brenton-greek.txt').write_text('Brenton Greek Septuagint with Apocrypha. Public domain.\nhttps://ebible.org/grcbrent/copyright.htm\nDownloaded from https://harmony.cx/Scriptures/grcbrent_usfm.zip\nUSFM formatting converted; Greek words and punctuation preserved.\n')
    shutil.copyfile(WORK/'lxx-morph/LICENSE-DATA',licensepath/'openscriptorium-morphology.txt')
    shutil.copyfile(WORK/'morpheus-readme.txt',licensepath/'perseus-morpheus.txt')
    if (LEX/'licenses').exists():
        for src in (LEX/'licenses').iterdir():
            if src.is_file():shutil.copyfile(src,licensepath/src.name)
    if (LEX/'validation-report.json').exists():
        shutil.copyfile(LEX/'validation-report.json',OUT/'lexicon-validation-report.json')
    (licensepath/'morphgnt-attribution.md').write_text('Tauber, J. K., ed. (2017) MorphGNT: SBLGNT Edition. Version 6.12. DOI 10.5281/zenodo.376200.\n\nhttps://github.com/morphgnt/sblgnt\n\nMorphological parsing and lemmatization: CC BY-SA 3.0, https://creativecommons.org/licenses/by-sa/3.0/.\nAdapted into a word-form index of possible analyses; original source references retained.\n')
    print(json.dumps({'totals':dict(totals),'dataMB':sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())/1e6},indent=2))

if __name__=='__main__':main()
