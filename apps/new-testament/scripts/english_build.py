"""Import the public-domain Douay–Rheims Challoner NT from Gutenberg #1581.
The source's own scripture paragraphs are preserved verbatim except whitespace.
Its explanatory annotations are retained separately, not mixed into verse text.
"""
from pathlib import Path
from collections import Counter
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/english'
SOURCE=WORK/'douay-rheims-complete-gutenberg.txt'
BOOKS=[
 ('Matthew','Matthew',28,'THE HOLY GOSPEL OF JESUS CHRIST ACCORDING TO SAINT MATTHEW'),
 ('Mark','Mark',16,'THE HOLY GOSPEL OF JESUS CHRIST ACCORDING TO ST. MARK'),
 ('Luke','Luke',24,'THE HOLY GOSPEL OF JESUS CHRIST ACCORDING TO ST. LUKE'),
 ('John','John',21,'THE HOLY GOSPEL OF JESUS CHRIST ACCORDING TO ST. JOHN'),
 ('Acts','Acts',28,'THE ACTS OF THE APOSTLES'),
 ('Romans','Romans',16,'THE EPISTLE OF ST. PAUL THE APOSTLE TO THE ROMANS'),
 ('I Corinthians','1 Corinthians',16,'THE FIRST EPISTLE OF ST. PAUL TO THE CORINTHIANS'),
 ('II Corinthians','2 Corinthians',13,'THE SECOND EPISTLE OF ST. PAUL TO THE CORINTHIANS'),
 ('Galatians','Galatians',6,'THE EPISTLE OF ST. PAUL TO THE GALATIANS'),
 ('Ephesians','Ephesians',6,'THE EPISTLE OF ST. PAUL TO THE EPHESIANS'),
 ('Philippians','Philippians',4,'THE EPISTLE OF ST. PAUL TO THE PHILIPPIANS'),
 ('Colossians','Colossians',4,'THE EPISTLE OF ST. PAUL TO THE COLOSSIANS'),
 ('I Thessalonians','1 Thessalonians',5,'THE FIRST EPISTLE OF ST. PAUL TO THE THESSALONIANS'),
 ('II Thessalonians','2 Thessalonians',3,'THE SECOND EPISTLE OF ST. PAUL TO THE THESSALONIANS'),
 ('I Timothy','1 Timothy',6,'THE FIRST EPISTLE OF ST. PAUL TO TIMOTHY'),
 ('II Timothy','2 Timothy',4,'THE SECOND EPISTLE OF ST. PAUL TO TIMOTHY'),
 ('Titus','Titus',3,'THE EPISTLE OF ST. PAUL TO TITUS'),
 ('Philemon','Philemon',1,'THE EPISTLE OF ST. PAUL TO PHILEMON'),
 ('Hebrews','Hebrews',13,'THE EPISTLE OF ST. PAUL TO THE HEBREWS'),
 ('James','James',5,'THE CATHOLIC EPISTLE OF ST. JAMES THE APOSTLE'),
 ('I Peter','1 Peter',5,'THE FIRST EPISTLE OF ST. PETER THE APOSTLE'),
 ('II Peter','2 Peter',3,'THE SECOND EPISTLE OF ST. PETER THE APOSTLE'),
 ('I John','1 John',5,'THE FIRST EPISTLE OF ST. JOHN THE APOSTLE'),
 ('II John','2 John',1,'THE SECOND EPISTLE OF ST. JOHN THE APOSTLE'),
 ('III John','3 John',1,'THE THIRD EPISTLE OF ST. JOHN THE APOSTLE'),
 ('Jude','Jude',1,'THE CATHOLIC EPISTLE OF ST. JUDE'),
 ('Revelation','Apocalypse',22,'THE APOCALYPSE OF ST. JOHN THE APOSTLE')]
normalize=lambda s:re.sub(r'\s+',' ',s).strip()
slug=lambda name:name.lower().replace(' ','-')
text=SOURCE.read_text(encoding='utf-8-sig')
starts=[]
for name,traditional,chapters,heading in BOOKS:
 matches=list(re.finditer(r'^'+re.escape(heading)+r'$',text,re.M))
 assert len(matches)==1,(name,len(matches))
 starts.append(matches[0].end())
end=text.index('\nAPPENDICES\n', starts[-1])
raw_dir=WORK/'books';raw_dir.mkdir(exist_ok=True)
lookup={};source_parts=[];stats=[]
for i,(name,traditional,chapter_count,heading) in enumerate(BOOKS):
 piece=text[starts[i]: starts[i+1] if i+1<len(starts) else end]
 # Every marked verse is a separate paragraph. Subsequent paragraphs are annotations.
 paragraphs=re.split(r'\n[ \t]*\n+',piece)
 chapters=[[] for _ in range(chapter_count)];last=None
 for para in paragraphs:
  para=para.strip()
  # Source transcription omits the chapter prefix on this one verse marker.
  if name=='I Corinthians' and para.startswith('9. I wrote to you in an epistle'): para='5:'+para
  m=re.match(r'^(\d+):(\d+)\.\s*([\s\S]+)$',para)
  if m:
   ch,v,body=m.groups();ch=int(ch);v=int(v)
   assert 1<=ch<=chapter_count,(name,ch)
   verse={'n':v,'text':normalize(body),'refs':[{'book':name,'chapter':ch,'verse':v}]}
   assert (name,ch,v) not in lookup,(name,ch,v)
   lookup[name,ch,v]=verse;chapters[ch-1].append(verse);last=verse
   source_parts.append((name,ch,v,normalize(body)))
  elif para and last and not re.search(r'\bChapter \d+\s*$',para):
   # Most classic annotations have an ellipsis heading. Four short annotations
   # use a simple sentence instead; recognize those explicitly rather than
   # treating chapter introductions or the next book's heading as annotations.
   short_note_prefixes=(
    'One of the Pharisees: that is, Simon.',
    'See the annotation of St. Matt. 26. 11.',
    'God only is essentially true.',
    'The delights of a day: that is, the short delights of this world,',
   )
   if re.search(r'\.\s*\.\s*\.',para) or para.startswith(short_note_prefixes):
    last.setdefault('sourceNotes',[]).append(normalize(para))
 for ch,verses in enumerate(chapters,1):
  ns=[v['n'] for v in verses]
  assert ns==list(range(1,len(verses)+1)),(name,ch,ns)
 data={'book':name,'id':slug(name),'traditionalTitle':traditional,'translation':'Douay–Rheims, Challoner revision','source':'https://www.gutenberg.org/ebooks/1581','license':'Public domain','chapters':chapters}
 (raw_dir/(slug(name)+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 stats.append({'book':name,'id':slug(name),'chapters':chapter_count,'verses':sum(map(len,chapters)),'verseCounts':[len(c) for c in chapters]})
metadata={'translation':'Douay–Rheims, Challoner revision','source':'https://www.gutenberg.org/ebooks/1581','download':'https://www.gutenberg.org/ebooks/1581.txt.utf-8','license':'Public domain in the USA','textBasis':'Latin Vulgate; compared historically with Hebrew, Greek, and other editions','sourceSha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'books':stats,'totalBooks':len(stats),'totalChapters':sum(b['chapters'] for b in stats),'totalVerses':len(source_parts),'sourceNotes':sum(len(v.get('sourceNotes',[])) for v in lookup.values())}
(WORK/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
print(json.dumps({k:metadata[k] for k in ('totalBooks','totalChapters','totalVerses','sourceNotes')},indent=2))
for key in [('Acts',19,40),('II Corinthians',13,12),('II Corinthians',13,13),('III John',1,14),('Revelation',12,18),('Revelation',13,1)]:
 print(key,json.dumps(lookup.get(key),ensure_ascii=False))
