"""Normalize the freely licensed Perseus LSJ TEI without inventing definitions.

LSJ's Beta Code is converted to readable polytonic Greek. Translation phrases are
retained as a concise preview; the full entry remains available as plain text.
This script does not correct or supplement dictionary content.
"""
from pathlib import Path
from collections import defaultdict
import json, re, unicodedata
from urllib.parse import quote
from copy import deepcopy
from lxml import etree as ET

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/lexicon'
LETTERS=dict(zip('abgdezhqiklmncoprstufxywv','αβγδεζηθικλμνξοπρστυφχψωϝ'))
MARKS={'(':'\u0314',')':'\u0313','/':'\u0301','\\':'\u0300','=':'\u0342','+':'\u0308','|':'\u0345','_':'\u0304','^':'\u0306'}

def beta(s):
    groups=[];pending='';capital=False
    for c in s:
        low=c.lower()
        if c=='*':capital=True;continue
        if c in MARKS:
            if groups and groups[-1][2] and not capital:groups[-1][1]+=MARKS[c]
            else:pending+=MARKS[c]
            continue
        if low in LETTERS:
            letter=LETTERS[low]
            if capital:letter=letter.upper()
            groups.append([letter,pending,True]);pending='';capital=False
        else:
            groups.append([c,'',False]);pending='';capital=False
    for i,g in enumerate(groups):
        if g[0]=='σ' and (i+1==len(groups) or not groups[i+1][2]):g[0]='ς'
    return unicodedata.normalize('NFC',''.join(a+b for a,b,_ in groups))

def canonical(s):
    # Vowel-quantity marks are lexicographic additions absent in the reading
    # lemmas. Accents, breathings, and iota subscripts are never discarded.
    s=unicodedata.normalize('NFD',s).lower()
    s=''.join(c for c in s if c not in '\u0304\u0306')
    return unicodedata.normalize('NFC',s).replace('ς','σ').replace('’',"'").strip()

def compact(s):return re.sub(r'\s+',' ',s).strip()

def readable(node,inherited_greek=False):
    greek=node.get('lang','')=='greek' or (inherited_greek and not node.get('lang'))
    out=[]
    if node.text:out.append(beta(node.text) if greek else node.text)
    for child in node:
        if isinstance(child.tag,str):out.append(readable(child,greek))
        if child.tail:out.append(beta(child.tail) if greek else child.tail)
    return ''.join(out)

def primary_segment(node):
    """LSJ's compact 'gloss' records can contain several neighboring headings.

    Keep only the segment headed by this indexed key. This is extraction of
    existing text, not an inferred equivalence between those headings.
    """
    if node.get('type')!='gloss' or len(node.findall('.//orth'))<2:return node,False
    segment=deepcopy(node);cut=segment.findall('.//orth')[1];first=True
    while cut is not segment:
        parent=cut.getparent();at=parent.index(cut)
        for child in list(parent)[at if first else at+1:]:parent.remove(child)
        if not first:cut.tail=None
        cut=parent;first=False
    return segment,True

def preview_phrase(tr):
    # Perseus also marks some comparative-language examples with <tr>.
    # Such examples stay in the full entry but are not English glosses.
    previous=tr.getprevious()
    lead=(previous.tail if previous is not None else tr.getparent().text) or ''
    if re.search(r'\b(?:Skt|Lith|Oslav|Lat|Goth|OHG|MHG|Germ)\.',lead):return ''
    return compact(readable(tr)).strip(' ,.;:')

def main():
    entries={};index=defaultdict(list)
    for path in sorted((WORK/'lsj-raw').glob('grc.lsj.perseus-eng*.xml')):
        parser=ET.XMLParser(load_dtd=False,resolve_entities=False,no_network=True)
        tree=ET.parse(str(path),parser)
        for node in tree.findall('.//entryFree'):
            source_id=node.get('id','');key=node.get('key','')
            if not re.fullmatch(r'n\d+[a-z]?',source_id):continue
            entry_id='LSJ'+source_id[1:]
            beta_head=re.sub(r'\d+$','',key)
            lemma=beta(beta_head)
            node,segmented=primary_segment(node)
            orth=node.find('orth')
            citation=compact(readable(orth)) if orth is not None else lemma
            phrases=[]
            for tr in node.findall('.//tr'):
                phrase=preview_phrase(tr)
                if phrase and phrase not in phrases:phrases.append(phrase)
            # Senses are flat siblings with explicit level values. Sampling
            # main senses avoids taking several incidental translations from
            # just the first sense of a long entry such as logos.
            preview=[]
            for sense in node.findall('sense'):
                if int(sense.get('level','1'))<=2:
                    for tr in sense.findall('tr')[:1]:
                        phrase=preview_phrase(tr)
                        if phrase and phrase not in preview:preview.append(phrase)
            if not preview:preview=phrases[:8]
            preview=preview[:12]
            description=compact(readable(node))
            preview_kind='source translation phrases'
            if not preview:
                # Direct titles include literal proper names, e.g. Joshua.
                # Bibliographic book titles nested inside citations are excluded.
                titles=[]
                for child in node:
                    if child.tag=='bibl':break
                    if child.tag=='title' and child.get('lang')!='greek':
                        title=compact(readable(child))
                        if title and any(c.islower() for c in title) and all(c.isalpha() or c in " '-" for c in title):titles.append(title)
                preview=titles[:1]
                preview_kind='source name or title'
            if not preview:
                preview=[description[:220]+('…' if len(description)>220 else '')]
                preview_kind='opening entry excerpt'
            entry={'id':entry_id,'strong':'','lemma':lemma,'citation':citation,
                'gloss':'; '.join(preview),'definition':description,
                'source':'Liddell–Scott–Jones (Perseus)','sourceId':source_id,
                'sourceUrl':'https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.04.0057:entry='+quote(key,safe=''),
                'license':'CC-BY-SA-4.0',
                'previewKind':preview_kind,
                'definitionNote':'LSJ covers ancient Greek broadly. The preview contains '+preview_kind+'; the full entry supplies their contexts. These are dictionary senses, not a generated translation of this verse.'}
            if segmented:entry['definitionNote']+=' This is the indexed headword’s segment from a source record containing several headings.'
            entries[entry_id]=entry
            index[canonical(lemma)].append(entry_id)
        print(path.name,len(entries),flush=True)
    (WORK/'lsj-entries.json').write_text(json.dumps(entries,ensure_ascii=False,separators=(',',':')))
    (WORK/'lsj-index.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')))
    print('LSJ entries',len(entries),'headwords',len(index))

if __name__=='__main__':main()
