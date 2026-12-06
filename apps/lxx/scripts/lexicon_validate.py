"""Validate source segmentation, dictionary references and downloadable shards."""
from pathlib import Path
import json
from lxml import etree as ET
from lexicon_lsj import canonical, compact, primary_segment, readable

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/lexicon';OUT=WORK/'compiled'

def main():
    entries=json.loads((OUT/'lexicon.json').read_text())
    index=json.loads((OUT/'lemma-index.json').read_text())
    shards={}
    for path in (OUT/'shards').glob('*.json'):
        part=json.loads(path.read_text())
        assert not set(part)&set(shards),'Duplicate entry in shards'
        shards.update(part)
    assert entries==shards,'Shard data differs from compiled dictionary'
    assert all(k in entries for m in index.values() for k in m['keys'])
    assert all(e['definition'] for e in entries.values())
    assert canonical('ἤ')!=canonical('ἦ')
    assert canonical('ᾗ')!=canonical('ἥ')
    assert len([k for k in index['ὅς']['keys'] if k.startswith('LSJ')])>=2
    assert entries['LSJ50171']['gloss']=='Joshua'
    assert 'anointed' in entries['LSJ114725']['gloss']
    assert 'yas' not in entries['LSJ75512']['gloss']
    checked=segmented=0;samples=[]
    for path in (WORK/'lsj-raw').glob('*.xml'):
        tree=ET.parse(str(path),ET.XMLParser(load_dtd=False,resolve_entities=False,no_network=True))
        for node in tree.findall('.//entryFree'):
            key='LSJ'+node.get('id','')[1:]
            if key not in entries:continue
            segment,was_segmented=primary_segment(node)
            assert entries[key]['definition']==compact(readable(segment)),key
            checked+=1
            if was_segmented:
                assert len(segment.findall('.//orth'))==1,key
                segmented+=1
                if len(samples)<5:samples.append({'key':key,'lemma':entries[key]['lemma'],'definition':entries[key]['definition']})
    report={'dictionaryEntries':len(entries),'indexedLemmas':len(index),'lsjDefinitionsComparedWithSource':checked,
      'groupedGlossRecordsTrimmedBeforeSecondHeadword':segmented,
      'adjacentHeadwordSectionsInTrimmedRecords':0,'segmentationSamples':samples,
      'allReferencedKeysPresent':True,'shardsEqualCompiledDictionary':True,'accentDistinctionsPreserved':True,
      'joshuaAndAnointedSourcePreviewsVerified':True,'emptyDefinitions':0}
    (OUT/'validation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
