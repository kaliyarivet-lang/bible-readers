"""Build Greek dictionary data from public-domain Dodson and MorphGNT's CC BY-SA lexicon.

Requires PyYAML. Lookup retains all homonyms and uses explicit MorphGNT Strong mappings;
it never guesses by edit distance or by removing accents. Source Greek text is untouched.
"""
from pathlib import Path
from collections import defaultdict, Counter
import json, re, unicodedata, xml.etree.ElementTree as ET
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'data-work/lexicon'
INVENTORY = ROOT/'data-work/greek/lemma-inventory.json'
DODSON_URL = 'https://github.com/biblicalhumanities/Dodson-Greek-Lexicon'
MORPH_URL = 'https://github.com/morphgnt/morphological-lexicon'

def write(name, data):
    (WORK/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def text(node):
    return re.sub(r'\s+',' ',''.join(node.itertext())).strip() if node is not None else ''
def canonical(s):
    return unicodedata.normalize('NFC',s)
def transliterate(word):
    """Unaccented scholarly-style romanization, not a phonetic pronunciation guide."""
    groups=[]
    for c in unicodedata.normalize('NFD',word):
        if unicodedata.combining(c) and groups: groups[-1][1]+=c
        else: groups.append([c,''])
    base={'α':'a','β':'b','γ':'g','δ':'d','ε':'e','ζ':'z','η':'ē','θ':'th','ι':'i','κ':'k','λ':'l','μ':'m','ν':'n','ξ':'x','ο':'o','π':'p','ρ':'r','σ':'s','ς':'s','τ':'t','υ':'y','φ':'ph','χ':'ch','ψ':'ps','ω':'ō'}
    vowels='αεηιουω'; out=[]
    for i,(c,marks) in enumerate(groups):
        l=c.lower(); v=base.get(l,c)
        prev=groups[i-1][0].lower() if i else ''
        nxt=groups[i+1][0].lower() if i+1<len(groups) else ''
        if l=='γ' and nxt in 'γκχξ': v='n'
        if l=='υ' and prev in 'αεηο' and '\u0308' not in marks: v='u'
        if '\u0314' in marks:
            if l=='ρ':v='rh'
            elif i==1 and prev in vowels and l in 'ιυ' and '\u0308' not in marks and out:out[0]=('H'+out[0][0].lower()+out[0][1:]) if out[0][0].isupper() else 'h'+out[0]
            else:v='h'+v
        if '\u0345' in marks:v+='i'
        if c.isupper():v=v[0].upper()+v[1:]
        out.append(v)
    return ''.join(out)

root=ET.parse(WORK/'dodson.xml').getroot(); ns={'d':root.tag.split('}')[0][1:]}
entries={}; accented=defaultdict(list); by_strong=defaultdict(list)
for node in root.findall('d:entry',ns):
    lemma,number=node.attrib['n'].rsplit(' | ',1); strong='G'+str(int(number)); key=strong if strong not in entries else strong+'-2'
    entry={'id':key,'strong':strong,'lemma':lemma,'citation':text(node.find('d:orth',ns)),
      'gloss':text(node.find("d:def[@role='brief']",ns)),
      'definition':text(node.find("d:def[@role='full']",ns)),
      'transliteration':transliterate(lemma),'source':'Dodson Greek Lexicon',
      'sourceUrl':DODSON_URL,'license':'CC0-1.0 / public domain'}
    entries[key]=entry;accented[canonical(lemma)].append(key);by_strong[strong].append(key)

morph=yaml.safe_load((WORK/'morph-lexemes.yaml').read_text(encoding='utf-8'))
inventory=json.loads(INVENTORY.read_text(encoding='utf-8'))['lemmas']
index={}; stats=Counter(); missing=[]; ambiguities=[]; variant_count=0
# The one new middle-voice lemma missing from the older map: Dodson G4879 itself
# explicitly gives its middle sense. This is a documented cross-reference, not fuzzy lookup.
DOCUMENTED_ALIASES={'συναπάγομαι':{'keys':['G4879'],'note':'MorphGNT uses the middle-voice lemma συναπάγομαι; Dodson G4879 lists its middle sense under συναπάγω.'}}
for i,item in enumerate(inventory,1):
    lemma=item['lemma']; rec=morph.get(lemma,{})
    strongs=rec.get('strongs',[]);strongs=strongs if isinstance(strongs,list) else [strongs]
    explicit=[k for n in strongs for k in by_strong.get('G'+str(n),[])]
    exact_explicit=[k for k in explicit if canonical(entries[k]['lemma'])==canonical(lemma)]
    cited_explicit=[k for k in explicit if entries[k]['citation']==rec.get('dodson-entry')]
    if exact_explicit:explicit=exact_explicit
    elif cited_explicit:explicit=cited_explicit
    direct=accented.get(canonical(lemma),[])
    if explicit:
        keys=explicit; match='MorphGNT lexical cross-reference'
    elif direct:
        keys=list(direct); match='Exact accented headword'
    elif lemma in DOCUMENTED_ALIASES:
        keys=DOCUMENTED_ALIASES[lemma]['keys'];match='Documented middle-voice cross-reference'
    elif rec.get('gloss'):
        key=f'L{i:04d}';gloss=rec['gloss'];gloss='; '.join(gloss) if isinstance(gloss,list) else str(gloss)
        entries[key]={'id':key,'strong':'','lemma':lemma,'citation':rec.get('full-citation-form',lemma),
          'gloss':gloss,'definition':gloss,'transliteration':transliterate(lemma),'pos':rec.get('pos',''),
          'source':'MorphGNT Morphological Lexicon','sourceUrl':MORPH_URL,'license':'CC-BY-SA-3.0',
          'definitionNote':'Concise lexical gloss from the MorphGNT Morphological Lexicon; no longer dictionary entry is supplied for this headword.'}
        keys=[key];match='MorphGNT lexical gloss'
    else:
        keys=[];match='Unmatched';missing.append(item)
    mapping={'keys':keys,'matchType':match}
    if lemma in DOCUMENTED_ALIASES:mapping['note']=DOCUMENTED_ALIASES[lemma]['note']
    if len(keys)>1:
        mapping['note']='This lemma is associated with more than one dictionary entry. These are lexical alternatives, not a claim that every sense applies in this verse.'
        ambiguities.append({'lemma':lemma,'keys':keys,'count':item['count']})
    if keys and canonical(entries[keys[0]]['lemma'])!=canonical(lemma):variant_count+=1
    index[lemma]=mapping;stats[match]+=1
    if keys:stats['coveredOccurrences']+=item['count']
    for key in keys:
        if key.startswith('G') and rec.get('dodson-pos'):entries[key].setdefault('pos',rec['dodson-pos'])

(WORK/'shards').mkdir(exist_ok=True)
shards=defaultdict(dict)
for key,entry in entries.items():
    bucket=int(re.match(r'G(\d+)',key).group(1))//200 if key.startswith('G') else 0
    shards[bucket][key]=entry
for bucket,entry in shards.items():write(f'shards/{bucket}.json',entry)
write('lexicon.json',entries);write('lemma-index.json',index)
coverage={'lemmas':len(inventory),'entries':len(entries),'sourceEntries':len(root.findall('d:entry',ns)),'wordOccurrences':sum(i['count'] for i in inventory),
  'coveredOccurrences':stats['coveredOccurrences'],'matchedLemmas':sum(bool(x['keys']) for x in index.values()),'matches':dict(stats),
  'dictionarySpellingVariants':variant_count,'ambiguousLemmas':ambiguities,'missing':missing,'shards':len(shards),
  'normalization':'NFC only for dictionary headword equivalence; no unaccented or edit-distance guessing; printed text is not normalized.'}
write('coverage.json',coverage)
write('credits.json',{
 'sources':[
 {'name':'Jeffrey Dodson Greek Lexicon','url':DODSON_URL,'license':'CC0 1.0 / public domain','licenseFile':'dodson-license.txt','attribution':'John Jeffrey Dodson; conversion by Ulrik Sandborg-Petersen; XML by the Biblical Humanities community.'},
 {'name':'Morphological Lexicon of the Greek New Testament','url':MORPH_URL,'license':'CC BY-SA 3.0','licenseUrl':'https://creativecommons.org/licenses/by-sa/3.0/','attribution':'James Tauber and MorphGNT contributors. Used for documented Strong-number cross-references and concise fallback glosses.'}],
 'transliteration':'Generated scholarly-style romanization from the dictionary headword, with long eta/omega and rough breathing represented. It is not a phonetic pronunciation guide.',
 'derivativeLicense':'CC BY-SA 3.0 for the combined lexical mapping; the underlying Dodson entries remain public domain.',
 'notes':['Only source-supplied glosses and definitions are used.','Greek headwords, not hypothetical Semitic-style roots, identify dictionary forms.','Multiple lexical entries for a lemma are preserved as alternatives.']})
assert not missing, f'Missing lexicon entries: {missing}'
assert coverage['coveredOccurrences']==coverage['wordOccurrences']
assert entries['G3056']['gloss']=='a word, speech, divine utterance, analogy'
assert entries['G26']['lemma']=='ἀγάπη'
assert index['συναπάγομαι']['keys']==['G4879']
print(json.dumps(coverage,ensure_ascii=False,indent=2))
