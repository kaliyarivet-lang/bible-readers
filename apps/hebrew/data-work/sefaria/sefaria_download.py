import json, urllib.request, urllib.parse, pathlib, concurrent.futures, time, re, collections, html
OUT=pathlib.Path(__file__).parent
BOOKS=['Genesis','Exodus','Leviticus','Numbers','Deuteronomy','Joshua','Judges','I Samuel','II Samuel','I Kings','II Kings','Isaiah','Jeremiah','Ezekiel','Hosea','Joel','Amos','Obadiah','Jonah','Micah','Nahum','Habakkuk','Zephaniah','Haggai','Zechariah','Malachi','Psalms','Proverbs','Job','Song of Songs','Ruth','Lamentations','Ecclesiastes','Esther','Daniel','Ezra','Nehemiah','I Chronicles','II Chronicles']
VERSION='Miqra according to the Masorah'
def load(book):
 path=OUT/(book.replace(' ','_')+'.json')
 if path.exists():return json.loads(path.read_text())
 url='https://www.sefaria.org/api/v3/texts/'+urllib.parse.quote(book,safe='')+'?version='+urllib.parse.quote('hebrew|'+VERSION,safe='')
 for attempt in range(4):
  try:
   d=json.load(urllib.request.urlopen(url,timeout=60));break
  except Exception:
   if attempt==3:raise
   time.sleep(1+attempt)
 v=next(v for v in d['versions'] if v['versionTitle']==VERSION)
 chapters=v['text']
 assert isinstance(chapters,list) and all(isinstance(c,list) for c in chapters),book
 assert all(isinstance(s,str) for c in chapters for s in c),book
 data={'book':book,'heTitle':d['heTitle'],'version':VERSION,'source':url,'versionSource':v['versionSource'],'license':v['license'],'versionNotes':v['versionNotes'],'chapters':chapters}
 path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 return data
if __name__=='__main__':
 rows=[];tags=collections.Counter();examples={}
 for d in concurrent.futures.ThreadPoolExecutor(5).map(load,BOOKS):
  s=json.dumps(d['chapters'],ensure_ascii=False)
  row={'book':d['book'],'chapters':len(d['chapters']),'verses':sum(map(len,d['chapters'])),'qamatzQatan':s.count('\u05c7'),'hatafQamatz':s.count('\u05b3'),'license':d['license']}
  rows.append(row)
  for t in re.findall(r'<[^>]+>',s):tags[t]+=1
  for c,vs in enumerate(d['chapters'],1):
   for v,t in enumerate(vs,1):
    for tag in re.findall(r'<[^>]+>',t):
     if tag not in examples:examples[tag]={'book':d['book'],'chapter':c,'verse':v,'text':t}
  print(row,flush=True)
 totals={'books':len(rows),'chapters':sum(x['chapters'] for x in rows),'verses':sum(x['verses'] for x in rows),'qamatzQatan':sum(x['qamatzQatan'] for x in rows),'hatafQamatz':sum(x['hatafQamatz'] for x in rows)}
 (OUT/'metadata.json').write_text(json.dumps({'version':VERSION,'books':rows,'totals':totals,'htmlTags':dict(tags),'tagExamples':examples},ensure_ascii=False,indent=2))
 print('TOTALS',totals,flush=True)
