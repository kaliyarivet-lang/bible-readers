#!/usr/bin/env python3
"""Align original Brenton English with the paired Brenton Greek edition.

Uses source verse labels, never positional/ordinal guesses. The only manual
clause mapping is documented Sirach 7:16–17. English-only Alexandrine readings
and the Proverbs 30 source notice remain explicitly labeled.
"""
from __future__ import annotations
import collections,copy,hashlib,json,re
from pathlib import Path
from english_build import ROOT, BASE, dump, norm


def load(path):return json.loads(path.read_text())


def main():
    books={p.stem:load(p) for p in sorted((ROOT/'books').glob('*.json'))}
    greek={b['id']:b for b in load(BASE/'data-work/greek/catalog.json')['books']}
    assert set(books)==set(greek)
    report={'method':'Exact source coordinate labels in paired eBible Brenton editions; all exceptional joins documented.','books':len(books),'chapters':0,'alignedRows':0,'textRows':0,'greekRows':0,'englishOnly':[],'noteOnly':[],'clauseSplits':[],'missingEnglish':[],'sourceVersePreservation':True,'sourceNotesPreservation':True,'chapterMetadataPreservation':True}
    for bid,book in books.items():
        aligned=copy.deepcopy(book)
        if bid=='sir':
            chapter=aligned['chapters'][6]
            at={v['n']:i for i,v in enumerate(chapter)}
            source16=chapter[at['16']];source17=chapter[at['17']]
            pieces=[('16','16','a','Number not thyself among the multitude of sinners,'),('17','17','a','Humble thy soul greatly:'),('17a','16','b','but remember that wrath will not tarry long.'),('17b','17','b','for the vengeance of the ungodly is fire and worms.')]
            assert source16['text']==pieces[0][3]+' '+pieces[2][3]
            assert source17['text']==pieces[1][3]+' '+pieces[3][3]
            assert not source16.get('sourceNotes') and not source17.get('sourceNotes')
            replacement=[]
            for target,source,part,text in pieces:
                row={'n':target,'text':text,'refs':[{'book':book['book'],'chapter':7,'verse':source,'part':part}], 'note':f"Brenton English 7:{source}, part {part}. Its clauses are shown in the order of the Greek source labels 16, 17, 17a and 17b; no words have been changed.", 'alignment':'source-clause'}
                replacement.append(row)
                report['clauseSplits'].append({'book':bid,'chapter':7,'target':target,'source':source,'part':part})
            chapter[at['16']:at['17']+1]=replacement
            prologue=['1','1a','1b','1c','1d','1e','1f','1g']
            for row in aligned['chapters'][0]:
                if row['n'] in prologue:
                    row['nLabel']='Prologue '+str(prologue.index(row['n'])+1)
                    row['prologue']=True
                elif row['n']=='1h':row['nLabel']='1'
            aligned.setdefault('notes',[]).append('Sirach’s prologue is retained at source labels 1:1–1g. Main-text 1:1 has the source key 1:1h. Display labels identify the prologue without changing bookmark coordinates.')
        if bid=='esg':
            aligned.setdefault('notes',[]).append('Greek Esther includes the additions in their source positions. Suffix verse labels are preserved, including the opening dream at 1:1–1r; the main narrative begins at source label 1:1s.')
        if bid=='ezr':
            aligned.setdefault('notes',[]).append('Ezra and Nehemiah form one 23-chapter book in this Greek/English source. Chapters 1–10 are Ezra; chapters 11–23 contain Nehemiah. An older electronic edition carried a standalone Nehemiah duplicate; this reader uses the combined Ezra and Nehemiah book in the current paired source.')
        if bid=='psa':
            aligned.setdefault('notes',[]).append('Psalm numbers follow this Septuagint edition, including Psalm 151. Source superscriptions and their verse labels are preserved; numbering differs from most English Bibles.')
        if bid=='jer':
            aligned.setdefault('notes',[]).append('Jeremiah follows Septuagint chapter order. Numbers therefore differ from the order in the Hebrew Bible and most English translations.')
        if bid=='dag':
            aligned.setdefault('notes',[]).append('This edition’s Greek Daniel includes the expanded chapter 3; Susanna and Bel and the Dragon are available as separate books. This is the Daniel text in the paired Brenton source, without substitution from a different Greek recension.')
        if bid=='pro':
            row=aligned['chapters'][29][0]
            assert row['n']=='1' and row['text']==''
            row['noteOnly']=True
            row['nLabel']='Source note'
            row['note']='In this edition, the material commonly numbered Proverbs 30 is printed within chapter 24. The English source supplies this notice at 30:1; the Greek source has no numbered verse in chapter 30.'
        assert len(aligned['chapters'])==greek[bid]['chapters']
        for cn,(chapter,gc) in enumerate(zip(aligned['chapters'],greek[bid]['verseNumbers']),1):
            gnums=set(gc);enums={v['n'] for v in chapter}
            missing=sorted(gnums-enums)
            report['missingEnglish'].extend({'book':bid,'chapter':cn,'n':n} for n in missing)
            for row in chapter:
                if row['n'] not in gnums:
                    if row.get('noteOnly'):
                        report['noteOnly'].append({'book':bid,'chapter':cn,'n':row['n']})
                    else:
                        assert bid=='1sa' and cn==17 and row['n'] in set(map(str,range(12,32))), ('Unexpected English-only verse',bid,cn,row['n'])
                        row['englishOnly']=True
                        row['alignment']='english-only-source-reading'
                        row['note']='Brenton’s Alexandrine appendix reading. The paired Greek source follows the shorter Vatican text here and has no verse at this label; the English has been preserved without inventing Greek words.'
                        report['englishOnly'].append({'book':bid,'chapter':cn,'n':row['n']})
            report['chapters']+=1;report['alignedRows']+=len(chapter);report['textRows']+=sum(bool(v['text']) for v in chapter);report['greekRows']+=len(gc)
        # Reconstitute English source verses from explicit original refs/parts.
        # This verifies exact text preservation despite Sirach's clause ordering.
        reconstructed=collections.defaultdict(list);notes=collections.defaultdict(list)
        for cn,chapter in enumerate(aligned['chapters'],1):
            for row in chapter:
                assert len(row['refs'])==1
                ref=row['refs'][0];key=(ref['chapter'],ref['verse'])
                reconstructed[key].append((ref.get('part',''),row['text']))
                notes[key].extend(row.get('sourceNotes',[]))
        for cn,chapter in enumerate(book['chapters'],1):
            for source in chapter:
                key=(cn,source['n']);parts=reconstructed.pop(key)
                actual=norm(' '.join(t for _,t in sorted(parts)))
                assert actual==source['text'],('Source text not preserved',bid,key)
                assert notes.pop(key)==source.get('sourceNotes',[]),('Source notes not preserved',bid,key)
        assert not reconstructed and not notes
        assert aligned.get('chapterMeta')==book.get('chapterMeta')
        dump(ROOT/'aligned'/f'{bid}.json',aligned)
    assert not report['missingEnglish']
    assert len(report['englishOnly'])==20 and len(report['noteOnly'])==1
    assert report['alignedRows']==report['greekRows']+21
    dump(ROOT/'alignment-report.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ['englishOnly','clauseSplits']},indent=2))

if __name__=='__main__':main()
