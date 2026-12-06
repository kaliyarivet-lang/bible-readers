"""Build the reader's sourced lexical lookup and download-sized dictionary shards.

LSJ is the primary dictionary. Dodson and MorphGNT supply additional source
definitions and explicit lexical cross-references. Matching preserves accents,
breathings and iota subscripts; it never guesses a lemma from a surface word.
Requires lxml (for lexicon_lsj.py) and PyYAML.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, json, re, shutil, unicodedata, xml.etree.ElementTree as ET
import yaml
from lexicon_lsj import canonical

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/lexicon'
OUT=WORK/'compiled'
DODSON_URL='https://github.com/biblicalhumanities/Dodson-Greek-Lexicon'
MORPH_URL='https://github.com/morphgnt/morphological-lexicon'

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

def node_text(node):
    return re.sub(r'\s+',' ',''.join(node.itertext())).strip() if node is not None else ''

def transliterate(word):
    """Scholarly romanization of the headword, not a pronunciation guide."""
    groups=[]
    for c in unicodedata.normalize('NFD',word):
        if unicodedata.combining(c) and groups:groups[-1][1]+=c
        else:groups.append([c,''])
    base={'α':'a','β':'b','γ':'g','δ':'d','ε':'e','ζ':'z','η':'ē','θ':'th','ι':'i','κ':'k','λ':'l','μ':'m','ν':'n','ξ':'x','ο':'o','π':'p','ρ':'r','σ':'s','ς':'s','τ':'t','υ':'y','φ':'ph','χ':'ch','ψ':'ps','ω':'ō'}
    vowels='αεηιουω';out=[]
    for i,(c,marks) in enumerate(groups):
        lower=c.lower();v=base.get(lower,c)
        prev=groups[i-1][0].lower() if i else ''
        nxt=groups[i+1][0].lower() if i+1<len(groups) else ''
        if lower=='γ' and nxt in 'γκχξ':v='n'
        if lower=='υ' and prev in 'αεηο' and '\u0308' not in marks:v='u'
        if '\u0314' in marks:
            if lower=='ρ':v='rh'
            elif i==1 and prev in vowels and lower in 'ιυ' and '\u0308' not in marks and out:
                out[0]=('H'+out[0][0].lower()+out[0][1:]) if out[0][0].isupper() else 'h'+out[0]
            else:v='h'+v
        if '\u0345' in marks:v+='i'
        if c.isupper():v=v[0].upper()+v[1:]
        out.append(v)
    return ''.join(out)

def inventory_items(data):
    if isinstance(data,dict):data=data.get('lemmas',data)
    if isinstance(data,dict):return [{'lemma':k,'count':v} for k,v in data.items()]
    return [{'lemma':x,'count':0} if isinstance(x,str) else x for x in data]

def build(inventory_path):
    inventory_path=inventory_path.resolve()
    entries=json.loads((WORK/'lsj-entries.json').read_text())
    lsj_index=json.loads((WORK/'lsj-index.json').read_text())
    root=ET.parse(WORK/'dodson.xml').getroot();ns={'d':root.tag.split('}')[0][1:]}
    dodson_index=defaultdict(list);by_strong=defaultdict(list)
    for node in root.findall('d:entry',ns):
        lemma,number=node.attrib['n'].rsplit(' | ',1)
        strong='G'+str(int(number));key=strong if strong not in entries else strong+'-2'
        entries[key]={'id':key,'strong':strong,'lemma':lemma,'citation':node_text(node.find('d:orth',ns)),
          'gloss':node_text(node.find("d:def[@role='brief']",ns)),
          'definition':node_text(node.find("d:def[@role='full']",ns)),
          'transliteration':transliterate(lemma),'source':'Dodson Greek Lexicon',
          'sourceUrl':DODSON_URL,'license':'CC0-1.0 / public domain',
          'definitionNote':'Dodson is a New Testament lexicon. These are its general dictionary senses; the Septuagint may use the word differently. The entry does not translate this verse.'}
        dodson_index[canonical(lemma)].append(key);by_strong[strong].append(key)
    morph=yaml.safe_load((WORK/'morph-lexemes.yaml').read_text(encoding='utf-8'))
    morph_index=defaultdict(list)
    for lemma in morph:morph_index[canonical(lemma)].append(lemma)
    inventory=json.loads(inventory_path.read_text(encoding='utf-8'))
    primary=inventory_items(inventory)
    hints=inventory_items(inventory.get('hintLemmas',[])) if isinstance(inventory,dict) else []
    # Index the entire provisional union as well, so future corpus rebuilds
    # cannot silently drop a dictionary mapping. Coverage below uses the
    # requested final candidate inventory, when supplied.
    provisional=json.loads((ROOT/'data-work/greek/raw-morpheus-lemmas.json').read_text())
    lemmas=sorted(set(x['lemma'] for x in primary+hints)|set(provisional)|set(morph))
    supplemental_ids={lemma:f'L{i:05d}' for i,lemma in enumerate(sorted(morph),1)}
    index={};needed=set();matched_types=Counter()
    for lemma in lemmas:
        canon=canonical(lemma)
        lsj_keys=lsj_index.get(canon,[])
        dodson_keys=list(dodson_index.get(canon,[]));explicit=[];supplement=[]
        for morph_lemma in morph_index.get(canon,[]):
            rec=morph[morph_lemma]
            strongs=rec.get('strongs',[]);strongs=strongs if isinstance(strongs,list) else [strongs]
            candidates=[k for n in strongs for k in by_strong.get('G'+str(n),[])]
            exact=[k for k in candidates if canonical(entries[k]['lemma'])==canon]
            cited=[k for k in candidates if entries[k]['citation']==rec.get('dodson-entry')]
            explicit.extend(exact or cited or candidates)
            if not candidates and rec.get('gloss'):
                key=supplemental_ids[morph_lemma]
                gloss=rec['gloss'];gloss='; '.join(gloss) if isinstance(gloss,list) else str(gloss)
                entries[key]={'id':key,'strong':'','lemma':morph_lemma,
                    'citation':rec.get('full-citation-form',morph_lemma),'gloss':gloss,'definition':gloss,
                    'transliteration':transliterate(morph_lemma),'pos':rec.get('pos',''),
                    'source':'MorphGNT Morphological Lexicon','sourceUrl':MORPH_URL,'license':'CC-BY-SA-3.0',
                    'definitionNote':'Concise source-supplied lexical gloss from the MorphGNT Morphological Lexicon. This resource describes New Testament vocabulary, not the context of this Septuagint verse.'}
                supplement.append(key)
        keys=list(dict.fromkeys(lsj_keys+dodson_keys+explicit+supplement))
        if lsj_keys:kind='Accent-preserving LSJ headword match'
        elif dodson_keys:kind='Accent-preserving Dodson headword match'
        elif explicit:kind='Explicit MorphGNT lexical cross-reference'
        elif supplement:kind='MorphGNT lexical gloss'
        else:kind='Unmatched'
        item={'keys':keys,'matchType':kind}
        if len(keys)>1:item['note']='Multiple source entries are retained as dictionary alternatives. This lookup does not decide which sense applies in this verse.'
        if explicit and any(canonical(entries[k]['lemma'])!=canon for k in explicit):
            item['crossReferenceNote']='Additional entries are linked by source-supplied MorphGNT Strong-number cross-references; their printed headwords may differ.'
        index[lemma]=item;needed.update(keys);matched_types[kind]+=1
    selected={key:entries[key] for key in sorted(needed)}
    shards=defaultdict(dict)
    for key,entry in selected.items():
        entry.setdefault('transliteration',transliterate(entry['lemma']))
        if key.startswith('LSJ'):bucket='lsj-'+str(int(re.match(r'LSJ(\d+)',key).group(1))//1000)
        elif key.startswith('G'):bucket=str(int(re.match(r'G(\d+)',key).group(1))//200)
        else:bucket='0'
        shards[bucket][key]=entry
    (OUT/'shards').mkdir(parents=True,exist_ok=True)
    for path in (OUT/'shards').glob('*.json'):path.unlink()
    for bucket,values in shards.items():write(OUT/'shards'/f'{bucket}.json',values)
    write(OUT/'lexicon.json',selected);write(OUT/'lemma-index.json',index)
    def coverage(items):
        return {'lemmas':len(items),'matchedLemmas':sum(bool(index[x['lemma']]['keys']) for x in items),
          'occurrences':sum(x.get('count',0) for x in items),
          'matchedOccurrences':sum(x.get('count',0) for x in items if index[x['lemma']]['keys']),
          'missing':sorted([x for x in items if not index[x['lemma']]['keys']],key=lambda x:-x.get('count',0))}
    report={'inventory':str(inventory_path.relative_to(ROOT)),'candidateLemmas':coverage(primary),'hintLemmas':coverage(hints),
      'indexedLemmas':len(index),'indexedMatchTypes':dict(matched_types),'dictionaryEntries':len(selected),
      'sourceCounts':dict(Counter(x['source'] for x in selected.values())),'shards':len(shards),
      'shardBytes':sum(p.stat().st_size for p in (OUT/'shards').glob('*.json')),
      'normalization':'Unicode NFC; case, final-sigma typography, apostrophe typography, and lexicographic vowel-quantity marks normalized for lookup only. Accents, breathings, diaereses, and iota subscripts retained. Source text is untouched.',
      'limits':['Candidate lemma coverage is not token-level contextual accuracy. A word can have several possible analyses, some with dictionary entries and others without.',
        'Raw Morpheus hints may contain incomplete analyses or inflected forms; mapping a hint does not make it a resolved parse.',
        'No edit-distance matching, blanket accent stripping, invented definitions, or contextually generated translations.']}
    write(OUT/'coverage.json',report)
    credits={'sources':[
      {'name':'Liddell–Scott–Jones Greek-English Lexicon (Perseus)','url':'https://github.com/PerseusDL/lexica','license':'CC BY-SA 4.0','licenseUrl':'https://creativecommons.org/licenses/by-sa/4.0/',
       'attribution':'Text provided under a CC BY-SA license by Perseus Digital Library, http://www.perseus.tufts.edu/, with funding from the National Endowment for the Humanities.',
       'bibliography':'Henry George Liddell and Robert Scott. A Greek-English Lexicon. Revised and augmented throughout by Sir Henry Stuart Jones, with Roderick McKenzie. Oxford: Clarendon Press, 1940. Machine-readable text: Perseus Project, Tufts University, 1995.',
       'changes':'Beta Code converted to Unicode; TEI formatting converted to plain text; source translation phrases or an opening entry excerpt used as a preview; selected entries divided into downloadable shards. No editorial corrections to dictionary content.'},
      {'name':'Jeffrey Dodson Greek Lexicon','url':DODSON_URL,'license':'CC0 1.0 / public domain','licenseUrl':'https://creativecommons.org/publicdomain/zero/1.0/',
       'attribution':'John Jeffrey Dodson; conversion by Ulrik Sandborg-Petersen; XML by the Biblical Humanities community.'},
      {'name':'Morphological Lexicon of the Greek New Testament','url':MORPH_URL,'license':'CC BY-SA 3.0','licenseUrl':'https://creativecommons.org/licenses/by-sa/3.0/',
       'attribution':'James Tauber and MorphGNT contributors. Used for explicit lexical cross-references and concise fallback glosses.'}],
      'derivativeLicense':'CC BY-SA 4.0 for the combined mapping and LSJ representation. The underlying sources retain their stated licenses.',
      'transliteration':'Generated scholarly-style romanization from the dictionary headword, with long eta/omega and rough breathing represented. It is not a phonetic pronunciation guide.',
      'notes':['Dictionary senses are not contextually resolved verse translations.','Greek dictionary headwords, not inferred Semitic-style roots, identify words.','Homographs and source alternatives are preserved.']}
    write(OUT/'credits.json',credits)
    (OUT/'licenses').mkdir(parents=True,exist_ok=True)
    for source,target in [
      ('lsj-raw/perseus-license.md','perseus-lsj-CC-BY-SA-4.0.md'),
      ('lsj-raw/lsj-readme.md','perseus-lsj-readme.md'),
      ('dodson-license.txt','dodson-license.txt'),
      ('dodson-provenance.txt','dodson-provenance.txt'),
      ('morph-lexemes-readme.md','morphgnt-lexicon-readme.md')]:
        shutil.copyfile(WORK/source,OUT/'licenses'/target)
    for mapping in index.values():
        assert all(key in selected for key in mapping['keys'])
    assert selected['LSJ50171']['gloss'].startswith('Joshua')
    assert 'anointed' in selected['LSJ114725']['gloss']
    assert canonical('ᾗ')!=canonical('ἥ')
    print(json.dumps({k:v for k,v in report.items() if k not in ['candidateLemmas','hintLemmas']},ensure_ascii=False,indent=2))
    print('candidate coverage', {k:v for k,v in report['candidateLemmas'].items() if k!='missing'})
    print('hint coverage', {k:v for k,v in report['hintLemmas'].items() if k!='missing'})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--inventory',type=Path,default=ROOT/'data-work/greek/raw-morpheus-lemmas.json')
    build(parser.parse_args().inventory)
