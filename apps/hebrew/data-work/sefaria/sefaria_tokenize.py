"""Turn Sefaria MAM HTML into lossless reading tokens with source annotations.

Hebrew vowels and cantillation are never normalized or reordered. The qere
(reading) is shown; ketiv (written) is retained in the first reading token's
`written` field. Footnotes are retained in the verse's `notes` array and, when
possible, the preceding word's `note`. Source paragraph and reversed-nun signs
remain tokens of kind `break`, and all other punctuation is retained.
"""
from __future__ import annotations
from html.parser import HTMLParser
from dataclasses import dataclass, field
from pathlib import Path
import json, re, collections, unicodedata

ROOT=Path(__file__).parent
OUT=ROOT/'tokenized'
OUT.mkdir(exist_ok=True)

@dataclass
class Node:
    tag:str
    attrs:dict=field(default_factory=dict)
    children:list=field(default_factory=list)
    @property
    def classes(self):return set(self.attrs.get('class','').split())
    def plain(self):return ''.join(c if isinstance(c,str) else c.plain() for c in self.children)
    def find(self,cl):
        found=[]
        for c in self.children:
            if isinstance(c,Node):
                if cl in c.classes: found.append(c)
                else:found.extend(c.find(cl))
        return found

class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root=Node('root');self.stack=[self.root];self.errors=[]
    def handle_starttag(self,tag,attrs):
        node=Node(tag,dict(attrs));self.stack[-1].children.append(node)
        if tag not in ('br','hr','img','input','meta','link'):self.stack.append(node)
    def handle_endtag(self,tag):
        if len(self.stack)>1 and self.stack[-1].tag==tag:self.stack.pop()
        else:self.errors.append('unexpected end '+tag)
    def handle_data(self,text):self.stack[-1].children.append(text)

KNOWN_CLASSES={'mam-spi-pe','mam-spi-samekh','mam-spi-invnun','mam-kq','mam-kq-k','mam-kq-q','mam-kq-trivial','mam-implicit-maqaf','footnote-marker','footnote'}
KNOWN_TAGS={'root','span','sup','i','b','big','small','br'}
UNKNOWN=collections.Counter()
ODD_QERE=[]

class Reading:
    def __init__(self):self.parts=[];self.length=0;self.annotations=[];self.breaks={};self.notes=[]
    def append(self,text):self.parts.append(text);self.length+=len(text)
    def visit(self,node):
        if isinstance(node,str):self.append(node);return
        for c in node.classes-KNOWN_CLASSES:UNKNOWN['class:'+c]+=1
        if node.tag not in KNOWN_TAGS:UNKNOWN['tag:'+node.tag]+=1
        if 'footnote-marker' in node.classes:return
        if 'footnote' in node.classes:
            note=node.plain().strip();self.notes.append({'kind':'source','text':note})
            self.annotations.append({'at':self.length,'note':note,'preceding':True});return
        if node.classes & {'mam-spi-pe','mam-spi-samekh','mam-spi-invnun'}:
            self.breaks[self.length]={'t':node.plain(),'kind':'break','type':next(iter(node.classes))}
            self.append('\ufffc');return
        if 'mam-kq' in node.classes:
            qs=node.find('mam-kq-q');ks=node.find('mam-kq-k')
            written=' '.join(k.plain().strip().strip('()').strip() for k in ks)
            if len(qs)!=1 or len(ks)!=1:ODD_QERE.append({'qere':[q.plain() for q in qs],'written':[k.plain() for k in ks]})
            if qs:
                reading=' '.join(q.plain().strip().strip('[]').strip() for q in qs)
                start=self.length;self.append(reading)
                if written:
                    self.annotations.append({'at':start,'end':self.length,'written':written,'preceding':False})
                    self.notes.append({'kind':'ketiv-qere','written':written,'reading':reading})
            elif written:
                self.notes.append({'kind':'ketiv-not-read','written':written})
            return
        if 'mam-kq-k' in node.classes:
            self.notes.append({'kind':'ketiv-not-read','written':node.plain().strip().strip('()')});return
        if 'mam-kq-q' in node.classes:
            reading=node.plain().strip().strip('[]').strip();self.append(reading)
            self.notes.append({'kind':'qere','reading':reading});return
        if node.tag=='br':return
        for child in node.children:self.visit(child)

def hebrew_word_char(c):
    return ('\u05d0'<=c<='\u05ea' or '\u05ef'<=c<='\u05f2' or c=='\u034f' or ('\u0591'<=c<='\u05c7' and unicodedata.category(c)=='Mn'))

def tokenize_html(source):
    p=Parser();p.feed(source);p.close()
    if p.errors or len(p.stack)!=1:raise ValueError(p.errors or 'Unclosed tag')
    r=Reading();r.visit(p.root);s=''.join(r.parts);tokens=[];positions=[]
    i=0
    while i<len(s):
        start=i
        if s[i]=='\ufffc':
            tokens.append(r.breaks[i]);positions.append((i,i+1));i+=1;continue
        if hebrew_word_char(s[i]):
            i+=1
            while i<len(s) and hebrew_word_char(s[i]):i+=1
            tokens.append({'t':s[start:i],'kind':'word'})
        elif s[i].isspace():
            i+=1
            while i<len(s) and s[i].isspace():i+=1
            tokens.append({'t':s[start:i],'kind':'punct'})
        else:
            i+=1;tokens.append({'t':s[start:i],'kind':'punct'})
        positions.append((start,i))
    for a in r.annotations:
        candidates=[ix for ix,t in enumerate(tokens) if t['kind']=='word' and
                    ((positions[ix][1]<=a['at']) if a['preceding'] else (positions[ix][0]<a['end'] and positions[ix][1]>a['at']))]
        if candidates:
            ix=candidates[-1] if a['preceding'] else candidates[0]
            for k in ('written','note'):
                if k in a:tokens[ix][k]=a[k] if k not in tokens[ix] else tokens[ix][k]+'; '+a[k]
    out={'tokens':tokens,'plainText':''.join(t['t'] for t in tokens)}
    if r.notes:out['notes']=r.notes
    assert all('\ufffc' not in t['t'] for t in tokens)
    return out

def main():
    books=json.loads((ROOT/'metadata.json').read_text())['books'];stats=[]
    for b in books:
        fn=b['book'].replace(' ','_')+'.json';d=json.loads((ROOT/fn).read_text())
        chapters=[[tokenize_html(v) for v in c] for c in d['chapters']]
        out={k:v for k,v in d.items() if k!='chapters'};out['chapters']=chapters
        (OUT/fn).write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
        words=[t for c in chapters for v in c for t in v['tokens'] if t['kind']=='word']
        row={'book':d['book'],'chapters':len(chapters),'verses':sum(map(len,chapters)),'words':len(words),'qamatzQatan':sum(t['t'].count('\u05c7') for t in words),'hatafQamatz':sum(t['t'].count('\u05b3') for t in words),'ketivQere':sum('written' in t for t in words)}
        stats.append(row);print(row,flush=True)
    summary={'books':stats,'totals':{k:sum(r[k] for r in stats) for k in ('chapters','verses','words','qamatzQatan','hatafQamatz','ketivQere')},'unknownMarkup':dict(UNKNOWN),'unusualQereGroups':ODD_QERE}
    (OUT/'metadata.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps(summary['totals']));print('unknown',dict(UNKNOWN))

if __name__=='__main__':main()
