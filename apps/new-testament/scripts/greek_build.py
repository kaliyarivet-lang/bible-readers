from pathlib import Path
from collections import Counter,defaultdict
import json,re,ast,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data-work/greek';BOOKS=OUT/'books';BOOKS.mkdir(parents=True,exist_ok=True)
# Shared explicit catalogue; parsing the literal avoids running the downloader.
tree=ast.parse((ROOT/'scripts/greek_download.py').read_text());NAMES=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='NAMES' for t in n.targets))
def punct_tokens(text):
 parts=re.split(r'([\u2E00-\u2E17]+[12]?)',text)
 return [dict(t=part,kind='punct',**({'editorial':True} if re.fullmatch(r'[\u2E00-\u2E17]+[12]?',part) else {})) for part in parts if part]

lemmas=defaultdict(lambda:{'count':0,'pos':set(),'examples':[]});counts=Counter();morphs=Counter();poss=Counter();special=Counter();inventory=[]
for bi,(abbr,name,gr) in enumerate(NAMES):
 raw=OUT/'raw'/f'{61+bi}-{abbr}-morphgnt.txt';rows=raw.read_text().splitlines();verses={};token_index=0
 for li,line in enumerate(rows):
  if not line.strip():continue
  fields=line.split()
  assert len(fields)==7,(raw.name,li,fields)
  ref,pos,morph,printed,word,normalized,lemma=fields
  assert len(ref)==6 and len(morph)==8,(ref,morph)
  b,c,v=map(int,[ref[:2],ref[2:4],ref[4:]])
  assert b==bi+1,(b,bi)
  key=(c,v)
  if key not in verses:verses[key]={'n':v,'tokens':[],'words':[]}
  vs=verses[key]
  if vs['words']:vs['tokens'].append({'t':' ','kind':'punct'})
  k=printed.find(word)
  assert k>=0,(printed,word)
  prefix=printed[:k];suffix=printed[k+len(word):]
  if prefix:vs['tokens'].extend(punct_tokens(prefix))
  token_index+=1
  vs['tokens'].append({'t':word,'kind':'word','lemma':lemma,'pos':pos,'morph':morph,'normalized':normalized,'id':f'{ref}-{len(vs["words"])+1}'})
  if suffix:vs['tokens'].extend(punct_tokens(suffix))
  vs['words'].append(printed)
  for char in prefix+suffix:special[char]+=1
  entry=lemmas[lemma];entry['count']+=1;entry['pos'].add(pos)
  if len(entry['examples'])<3:entry['examples'].append({'book':name,'chapter':c,'verse':v,'word':word})
  counts['words']+=1;morphs[morph]+=1;poss[pos]+=1
 chapters=[]
 for c in range(1,max(x[0] for x in verses)+1):
  chapter=[]
  for cc,v in sorted(verses):
   if cc!=c:continue
   verse=verses[(cc,v)];text=' '.join(verse.pop('words'))
   assert ''.join(t['t'] for t in verse['tokens'])==text
   verse['text']=text
   if name=='Mark' and c==16 and v==8:
    verse['notes']=[{'kind':'edition-note','text':'After verse 8, this MorphGNT distribution of SBLGNT prints a shorter ending of Mark inside double brackets. This additional Greek passage is not part of the Douay–Rheims translation shown here.'}]
   if name=='Mark' and c==16 and v==9:
    verse['notes']=[{'kind':'edition-note','text':'This MorphGNT distribution of SBLGNT prints Mark 16:9–20 inside double brackets, marking this longer ending as a passage whose textual status differs from the main text. The Douay–Rheims includes the longer ending.'}]
   chapter.append(verse)
  chapters.append(chapter)
 bookid=name.lower().replace(' ','-')
 book={'book':name,'id':bookid,'greek':gr,'section':('Gospels' if bi<4 else 'Acts' if bi==4 else 'Pauline Letters & Hebrews' if bi<=18 else 'Catholic Letters' if bi<=25 else 'Revelation'),'source':'SBLGNT — MorphGNT edition (6.12)','textLicense':'CC BY 4.0','analysisLicense':'CC BY-SA 3.0','chapters':chapters}
 (BOOKS/(bookid+'.json')).write_text(json.dumps(book,ensure_ascii=False,separators=(',',':')))
 chapter_inventory=[]
 for ci,ch in enumerate(chapters):
  nums=[v['n'] for v in ch]
  chapter_inventory.append({'chapter':ci+1,'verses':nums,'max':max(nums),'gaps':[v for v in range(1,max(nums)+1) if v not in nums]})
 inventory.append({'book':name,'id':bookid,'greek':gr,'chapters':chapter_inventory,'words':token_index})
 counts['books']+=1;counts['chapters']+=len(chapters);counts['verses']+=len(verses)
lemma_list=[{'lemma':k,'count':v['count'],'pos':sorted(v['pos']),'examples':v['examples']} for k,v in sorted(lemmas.items())]
(OUT/'lemma-inventory.json').write_text(json.dumps({'lemmas':lemma_list},ensure_ascii=False,indent=2))
(OUT/'verse-inventory.json').write_text(json.dumps({'books':inventory},ensure_ascii=False,indent=2))
coverage={'totals':dict(counts),'lemmas':len(lemma_list),'partsOfSpeech':dict(poss),'morphologyCodes':dict(morphs),'punctuationCharacters':dict(special),'sourceTextPreserved':True}
(OUT/'coverage.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2))
print(json.dumps({'totals':dict(counts),'lemmas':len(lemma_list),'partsOfSpeech':dict(poss),'punctuation':dict(special)},ensure_ascii=False))
for b in inventory:
 gaps=[{'chapter':c['chapter'],'gaps':c['gaps']} for c in b['chapters'] if c['gaps']]
 if gaps:print(b['book'],gaps)
