from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
import json,hashlib,time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data-work/greek';RAW=OUT/'raw';RAW.mkdir(parents=True,exist_ok=True)
NAMES=[('Mt','Matthew','Ματθαῖος'),('Mk','Mark','Μάρκος'),('Lk','Luke','Λουκᾶς'),('Jn','John','Ἰωάννης'),('Ac','Acts','Πράξεις'),('Ro','Romans','Πρὸς Ῥωμαίους'),('1Co','I Corinthians','Πρὸς Κορινθίους Αʹ'),('2Co','II Corinthians','Πρὸς Κορινθίους Βʹ'),('Ga','Galatians','Πρὸς Γαλάτας'),('Eph','Ephesians','Πρὸς Ἐφεσίους'),('Php','Philippians','Πρὸς Φιλιππησίους'),('Col','Colossians','Πρὸς Κολοσσαεῖς'),('1Th','I Thessalonians','Πρὸς Θεσσαλονικεῖς Αʹ'),('2Th','II Thessalonians','Πρὸς Θεσσαλονικεῖς Βʹ'),('1Ti','I Timothy','Πρὸς Τιμόθεον Αʹ'),('2Ti','II Timothy','Πρὸς Τιμόθεον Βʹ'),('Tit','Titus','Πρὸς Τίτον'),('Phm','Philemon','Πρὸς Φιλήμονα'),('Heb','Hebrews','Πρὸς Ἑβραίους'),('Jas','James','Ἰακώβου'),('1Pe','I Peter','Πέτρου Αʹ'),('2Pe','II Peter','Πέτρου Βʹ'),('1Jn','I John','Ἰωάννου Αʹ'),('2Jn','II John','Ἰωάννου Βʹ'),('3Jn','III John','Ἰωάννου Γʹ'),('Jud','Jude','Ἰούδα'),('Re','Revelation','Ἀποκάλυψις')]
def get(u):
 for attempt in range(3):
  try:return urlopen(Request(u,headers={'User-Agent':'MiqraReaderCorpus/1.0'}),timeout=45).read()
  except Exception:
   if attempt==2:raise
   time.sleep(1)
meta=OUT/'source-snapshot.json'
if meta.exists():commit=json.loads(meta.read_text())['commit']
else:commit=json.loads(get('https://api.github.com/repos/morphgnt/sblgnt/commits/master'))['sha']
base=f'https://raw.githubusercontent.com/morphgnt/sblgnt/{commit}/'
def fetch(item):
 i,(abbr,name,greek)=item
 file=f'{61+i}-{abbr}-morphgnt.txt';data=get(base+file);(RAW/file).write_bytes(data)
 return {'book':name,'greek':greek,'id':name.lower().replace(' ','-'),'number':i+1,'filename':file,'source':base+file,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
with ThreadPoolExecutor(max_workers=6) as ex:books=list(ex.map(fetch,enumerate(NAMES)))
(OUT/'README.md').write_bytes(get(base+'README.md'))
(OUT/'SBLGNT-LICENSE.txt').write_bytes(get('https://raw.githubusercontent.com/Faithlife/SBLGNT/master/LICENSE'))
(OUT/'SBLGNT-README.md').write_bytes(get('https://raw.githubusercontent.com/Faithlife/SBLGNT/master/README.md'))
meta.write_text(json.dumps({'repository':'https://github.com/morphgnt/sblgnt','commit':commit,'books':books,'textLicense':'CC BY 4.0','morphologyLicense':'CC BY-SA 3.0','copyright':'SBL Greek New Testament © 2010 Society of Biblical Literature and Logos Bible Software.','morphologyAttribution':'Tauber, J. K., ed. (2017) MorphGNT: SBLGNT Edition. Version 6.12. DOI 10.5281/zenodo.376200.'},ensure_ascii=False,indent=2))
print('Downloaded',len(books),'books;',sum(b['bytes'] for b in books),'bytes; commit',commit)
