import {parseMorph, lemmaKeys, dictionaryKey} from './morphology.mjs';
import {setupBookmarkTransfer} from './bookmark-transfer.mjs';

const $ = (selector, root=document) => root.querySelector(selector);
const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
const escape = (value='') => String(value).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function noteText(note){if(typeof note==='string')return note;if(note.kind==='ketiv-qere')return `Qere (read): ${note.reading}. Ketiv (written): ${note.written}.`;if(note.kind==='qere')return `Qere (read, without a corresponding written form): ${note.reading}.`;if(note.kind==='ketiv-not-read')return `Written but not read: ${note.written}.`;return note.text||note.note||'';}
const cap = (s='') => s ? s[0].toUpperCase()+s.slice(1) : '';
const stored = (key, fallback) => {try{return JSON.parse(localStorage.getItem('miqra:'+key)) ?? fallback;}catch{return fallback;}};
const save = (key, value) => {try{localStorage.setItem('miqra:'+key, JSON.stringify(value));return true;}catch{return false;}};
const mobile = () => window.matchMedia('(max-width:720px)').matches;
const prefs = Object.assign({size:mobile()?30:32,english:true,accents:true,colors:true,theme:document.documentElement.dataset.theme||'light'},stored('preferences',{}));
prefs.size = Math.max(24,Math.min(48,Number(prefs.size)||32));
const state = {catalog:null,book:null,chapter:null,chapterNo:1,selection:null,request:0,wordRequest:0,bookmarks:stored('bookmarks',[]),tab:'books'};
if(!Array.isArray(state.bookmarks)) state.bookmarks=[];
const chapterCache = new Map();
const lexiconCache = new Map();
let toastTimer;
let requestedVerse=1;
const emptyStudy = $('#word-content').innerHTML;

function notify(message){clearTimeout(toastTimer);$('#toast').textContent=message;$('#toast').hidden=false;toastTimer=setTimeout(()=>$('#toast').hidden=true,2700);}
async function getJSON(url){const response=await fetch(url);if(!response.ok) throw new Error(`Unable to load ${url} (${response.status}).`);return response.json();}
function shownHebrew(s){return prefs.accents ? s : s.replace(/[\u0591-\u05AF]/g,'');}
function applyPrefs(){
  document.documentElement.style.setProperty('--hebrew-size',prefs.size+'px');
  document.documentElement.dataset.theme=prefs.theme;
  document.body.classList.toggle('no-english',!prefs.english);
  document.body.classList.toggle('no-color',!prefs.colors);
  $('#show-english').checked=prefs.english;$('#show-accents').checked=prefs.accents;$('#show-colors').checked=prefs.colors;
  $('#font-size-value').value=prefs.size;$('#font-size-value').textContent=prefs.size;
  $('#font-smaller').disabled=prefs.size<=24;$('#font-larger').disabled=prefs.size>=48;
  $('#theme-toggle').setAttribute('aria-label',prefs.theme==='dark'?'Switch to light theme':'Switch to dark theme');
  document.querySelector('meta[name=theme-color]').content=prefs.theme==='dark'?'#132224':'#f5f7f6';
  save('preferences',prefs);
}
function bookmarkKey(book=state.book?.id,chapter=state.chapterNo,verse){return `${book}/${chapter}${verse?'/'+verse:''}`;}
function bookmarkLabel(item){return `${item.name} ${item.chapter}${item.verse?':'+item.verse:''}`;}
let bookmarkStorageAvailable=true;
const bookmarkIcon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M6 4h12v17l-6-4-6 4V4Z"/></svg>';
function commitBookmarks(items,message){
  state.bookmarks=items;bookmarkStorageAvailable=save('bookmarks',items);updateBookmarks();
  notify(bookmarkStorageAvailable?message:'Updated for this visit only. Browser storage is unavailable.');
}
function toggleBookmark(verse){
  if(!state.book)return;
  const key=bookmarkKey(state.book.id,state.chapterNo,verse),existing=state.bookmarks.some(b=>b.key===key);
  const item={key,book:state.book.id,name:state.book.name,chapter:state.chapterNo,...(verse?{verse}: {})};
  commitBookmarks(existing?state.bookmarks.filter(b=>b.key!==key):[...state.bookmarks,item],existing?`${bookmarkLabel(item)} bookmark removed`:`${bookmarkLabel(item)} bookmarked`);
}
function updateVerseBookmarks(){
  for(const button of $$('.verse-bookmark')){
    const verse=Number(button.dataset.verse),isSaved=state.bookmarks.some(b=>b.key===bookmarkKey(state.book?.id,state.chapterNo,verse));
    const label=`${isSaved?'Remove bookmark for':'Bookmark'} ${state.book?.name} ${state.chapterNo}:${verse}`;
    button.setAttribute('aria-pressed',String(isSaved));button.setAttribute('aria-label',label);button.title=label;
    button.closest('.verse').classList.toggle('is-bookmarked',isSaved);
  }
}
function updateBookmarks(){
  const isSaved=state.bookmarks.some(b=>b.key===bookmarkKey());
  $('#bookmark').setAttribute('aria-pressed',String(isSaved));$('#bookmark').setAttribute('aria-label',isSaved?'Remove chapter bookmark':'Bookmark this chapter');$('#bookmark span').textContent=isSaved?'Bookmarked':'Bookmark chapter';
  $('#saved-count').textContent=state.bookmarks.length;
  const container=$('#saved-list');container.replaceChildren();
  if(!state.bookmarks.length){container.innerHTML='<p class="empty-saved">Keep a passage close.<br>Tap the bookmark beside a verse, or Bookmark chapter at the top of the text.</p>';}
  for(const item of [...state.bookmarks].reverse()){
    const row=document.createElement('div');row.className='saved-item';
    const open=document.createElement('button');open.className='bookmark-open';open.type='button';open.setAttribute('aria-label',`Open bookmarked ${bookmarkLabel(item)}`);
    const reference=document.createElement('span');reference.textContent=bookmarkLabel(item);
    const kind=document.createElement('small');kind.className='bookmark-kind';kind.textContent=item.verse?'Verse':'Whole chapter';open.append(reference,kind);
    open.addEventListener('click',()=>navigate(item.book,item.chapter,item.verse));
    const remove=document.createElement('button');remove.className='remove-saved';remove.type='button';remove.textContent='×';remove.setAttribute('aria-label',`Remove bookmark for ${bookmarkLabel(item)}`);remove.title='Remove bookmark';
    remove.addEventListener('click',()=>{commitBookmarks(state.bookmarks.filter(b=>b.key!==item.key),`${bookmarkLabel(item)} bookmark removed`);($('.bookmark-open',container)||$('#saved-tab')).focus();});
    row.append(open,remove);container.append(row);
  }
  const storageNote=document.createElement('p');storageNote.className='bookmark-storage-note';storageNote.textContent=bookmarkStorageAvailable?'Bookmarks are saved in this browser on this device.':'Browser storage is unavailable. These changes last only for this visit.';container.append(storageNote);
  updateVerseBookmarks();
}
function setTab(tab){state.tab=tab;$('#books-tab').classList.toggle('active',tab==='books');$('#saved-tab').classList.toggle('active',tab==='saved');$('#books-tab').setAttribute('aria-selected',String(tab==='books'));$('#saved-tab').setAttribute('aria-selected',String(tab==='saved'));$('#book-list').hidden=tab!=='books';$('#saved-list').hidden=tab!=='saved';$('#bookmark-transfer').hidden=tab!=='saved';$('.book-search').hidden=tab!=='books';}
function renderLibrary(){
  if(!state.catalog)return;
  const filter=$('#book-search').value.trim().toLowerCase();const container=$('#book-list');container.replaceChildren();
  const sections=[['Torah','תורה'],['Prophets','נביאים'],['Writings','כתובים']];let count=0;
  for(const [name,he] of sections){
    const books=state.catalog.books.filter(b=>b.section===name&&(!filter||`${b.name} ${b.he}`.toLowerCase().includes(filter)));
    if(!books.length)continue;
    const group=document.createElement('section');group.className='book-group';
    const heading=document.createElement('h3');heading.className='book-group-title';heading.innerHTML=`<span>${escape(name)}</span><span class="hebrew" lang="he">${he}</span>`;group.append(heading);
    for(const book of books){
      const button=document.createElement('button');button.className='book-item'+(book.id===state.book?.id?' active':'');button.dataset.book=book.id;button.setAttribute('aria-current',book.id===state.book?.id?'page':'false');button.innerHTML=`<span>${escape(book.name)}</span><span class="chapter-count">${book.chapters}</span>`;button.addEventListener('click',()=>navigate(book.id,book.id===state.book?.id?state.chapterNo:1));group.append(button);count++;
    }
    container.append(group);
  }
  if(!count)container.innerHTML='<p class="empty-saved">No matching book. Try an English or Hebrew name.</p>';
}
function setLibrary(open){document.body.classList.toggle('library-open',open);$('#library-toggle').setAttribute('aria-expanded',String(open));if(open){window.scrollTo({top:0,behavior:'instant'});(state.tab==='books'?$('#book-search'):$('#saved-tab')).focus();}}
function findBook(value){return state.catalog?.books.find(b=>b.id===value.toLowerCase()||b.name.toLowerCase()===value.toLowerCase());}
function route(){
  if(!state.catalog)return;
  let parts=[];try{parts=decodeURIComponent(location.hash.slice(1)).split('/');}catch{}
  const last=stored('place',{});
  const book=findBook(parts[0]||last.book||'genesis')||state.catalog.books[0];
  const chapter=Math.max(1,Math.min(book.chapters,parseInt(parts[1]||last.chapter||1,10)||1));
  const verse=Math.max(1,parseInt(parts[2],10)||requestedVerse||1);requestedVerse=1;
  if(state.book?.id===book.id&&state.chapterNo===chapter&&state.chapter){scrollVerse(verse);return;}
  loadChapter(book,chapter,verse,parts[2]!==undefined);
}
function navigate(book,chapter=1,verse){
  setLibrary(false);requestedVerse=verse||1;
  const target=`#${book}/${chapter}${verse?'/'+verse:''}`;
  if(location.hash===target){if(state.book?.id===book&&state.chapterNo===chapter){scrollVerse(verse||1);return;}route();}else location.hash=target;
}
function adjacent(delta){
  if(!state.book||!state.catalog)return null;
  const index=state.catalog.books.findIndex(b=>b.id===state.book.id);let chapter=state.chapterNo+delta,book=state.book;
  if(chapter<1){book=state.catalog.books[index-1];chapter=book?.chapters;}
  else if(chapter>state.book.chapters){book=state.catalog.books[index+1];chapter=1;}
  return book?{book:book.id,chapter}:null;
}
function moveChapter(delta){const next=adjacent(delta);if(next)navigate(next.book,next.chapter);}
function updateHeading(){
  const book=state.book;
  document.title=`${book.name} ${state.chapterNo} · Miqra`;
  $('#section-label').textContent=book.section;$('#book-label').textContent=book.name;$('#chapter-title').textContent=`${book.name} ${state.chapterNo}`;$('#chapter-hebrew-title').textContent=book.he;$('#bottom-chapter').textContent=`${book.name} ${state.chapterNo}`;
  const ordinal={genesis:'FIRST',exodus:'SECOND',leviticus:'THIRD',numbers:'FOURTH',deuteronomy:'FIFTH'};
  $('#chapter-eyebrow').textContent=ordinal[book.id]?`THE ${ordinal[book.id]} BOOK OF THE TORAH`:`THE ${book.section.toUpperCase()} · ${book.name.toUpperCase()}`;
  $('#chapter-meta').textContent=`${book.verseCounts[state.chapterNo-1]} verses · Sefaria Hebrew · KJV`;
  const select=$('#chapter-select');select.replaceChildren();for(let i=1;i<=book.chapters;i++){const option=new Option(`Chapter ${i}`,i,false,i===state.chapterNo);select.add(option);}
  const verseSelect=$('#verse-select');verseSelect.replaceChildren();for(let i=1;i<=book.verseCounts[state.chapterNo-1];i++)verseSelect.add(new Option(i,i));
  $('#prev-chapter').disabled=$('#bottom-prev').disabled=!adjacent(-1);$('#next-chapter').disabled=$('#bottom-next').disabled=!adjacent(1);
  renderLibrary();updateBookmarks();
}
async function loadChapter(book,chapter,verse=1,focusVerse=false){
  const seq=++state.request;state.book=book;state.chapterNo=chapter;state.chapter=null;closeStudy(false);updateHeading();
  $('#verses').setAttribute('aria-busy','true');$('#verses').innerHTML='<div class="reader-loading"><span class="loading-circle"></span><p>Opening the text…</p></div>';$('#chapter-end').hidden=true;
  window.scrollTo({top:0,behavior:'instant'});
  const key=`${book.id}/${chapter}`;
  try{
    let data=chapterCache.get(key);if(!data){data=await getJSON(`./data/chapters/${key}.json`);chapterCache.set(key,data);}
    if(seq!==state.request)return;
    state.chapter=data;renderVerses();save('place',{book:book.id,chapter});$('#chapter-end').hidden=false;
    if(verse>1||focusVerse)requestAnimationFrame(()=>scrollVerse(verse));
  }catch(error){
    if(seq!==state.request)return;
    $('#verses').innerHTML='<div class="reader-error"><h2>The chapter could not be opened.</h2><p>Please check your connection and try again. Your saved place is still here.</p><button id="retry-chapter" class="compact-button primary">Try again</button></div>';
    $('#retry-chapter').addEventListener('click',()=>loadChapter(book,chapter,verse));
  }finally{if(seq===state.request)$('#verses').setAttribute('aria-busy','false');}
}
function refLabel(ref){const part=ref.part?String(ref.part):'';return Number(ref.verse)===0?`${ref.book} ${ref.chapter} superscription${part?' ('+part+')':''}`:`${ref.book} ${ref.chapter}:${ref.verse}${part}`;}
function englishRefNeeded(english,n){return english.heading||english.note||english.refs?.length!==1||english.refs?.some(ref=>ref.book!==state.book.name||Number(ref.chapter)!==state.chapterNo||Number(ref.verse)!==n||ref.part);}
function renderVerses(){
  if(!state.chapter)return;const container=$('#verses');const fragment=document.createDocumentFragment();
  state.chapter.verses.forEach((verse,vi)=>{
    const article=document.createElement('article');article.className='verse';article.id=`verse-${verse.n}`;article.setAttribute('aria-label',`${state.book.name} ${state.chapterNo}:${verse.n}`);
    const number=document.createElement('a');number.className='verse-number';number.href=`#${state.book.id}/${state.chapterNo}/${verse.n}`;number.textContent=String(verse.n).padStart(2,'0');number.setAttribute('aria-label',`Link to verse ${verse.n}`);
    const actions=document.createElement('div');actions.className='verse-actions';
    const verseBookmark=document.createElement('button');verseBookmark.type='button';verseBookmark.className='verse-bookmark';verseBookmark.dataset.verse=verse.n;verseBookmark.innerHTML=bookmarkIcon;verseBookmark.addEventListener('click',()=>toggleBookmark(verse.n));actions.append(number,verseBookmark);
    const body=document.createElement('div');body.className='verse-body';const hebrew=document.createElement('div');hebrew.className='verse-hebrew hebrew';hebrew.dir='rtl';hebrew.lang='he';
    verse.tokens.forEach((token,ti)=>{
      if(token.kind==='word'){
        const button=document.createElement('button');button.className='hebrew-word';button.type='button';button.textContent=shownHebrew(token.t);button.dataset.v=vi;button.dataset.t=ti;button.setAttribute('aria-label',`Study ${token.t}`);button.setAttribute('aria-pressed','false');button.addEventListener('click',()=>studyWord(vi,ti));hebrew.append(button);
      }else if(token.kind==='break'){
        const marker=document.createElement('span');marker.className='paragraph-mark';marker.textContent=token.t;marker.title=token.type?.includes('pe')?'Open paragraph':token.type?.includes('samekh')?'Closed paragraph':'Textual marker';hebrew.append(marker);
      }else hebrew.append(document.createTextNode(token.t));
    });if(!verse.tokens.some(t=>t.kind==='word')){hebrew.className='source-omission';hebrew.dir='ltr';hebrew.lang='en';hebrew.textContent='Hebrew text omitted in this edition.';}body.append(hebrew);
    if(verse.english){
      const english=document.createElement('p');english.className='verse-english'+(verse.english.heading?' heading':'');english.textContent=verse.english.text;body.append(english);
      if(englishRefNeeded(verse.english,verse.n)){
        const reference=document.createElement('span');reference.className='verse-ref';reference.textContent='KJV '+(verse.english.refs||[]).map(refLabel).join(' · ');body.append(reference);
      }
      if(verse.english.note){const note=document.createElement('p');note.className='verse-translation-note';note.textContent=verse.english.note;body.append(note);}
    }
    if(verse.notes?.length){
      const details=document.createElement('details');details.className='verse-notes';const summary=document.createElement('summary');summary.textContent='Text note';details.append(summary);const contents=document.createElement('div');contents.className='verse-note-content';for(const note of verse.notes){const p=document.createElement('p');p.textContent=noteText(note);p.dir='auto';contents.append(p);}details.append(contents);body.append(details);
    }
    article.append(actions,body);fragment.append(article);
  });container.replaceChildren(fragment);highlightSelection();updateVerseBookmarks();
}
function highlightSelection(){
  $$('.hebrew-word.selected').forEach(el=>{el.classList.remove('selected');el.setAttribute('aria-pressed','false');});
  if(state.selection){const button=$(`.hebrew-word[data-v="${state.selection.vi}"][data-t="${state.selection.ti}"]`);if(button){button.classList.add('selected');button.setAttribute('aria-pressed','true');}}
}
function scrollVerse(n){const el=$('#verse-'+n);if(el){$('#verse-select').value=n;el.scrollIntoView({behavior:'smooth',block:'start'});}}
async function dictionary(key){
  if(!key)return null;const numeric=key.match(/^H(\d+)/);const bucket=numeric?Math.floor(Number(numeric[1])/200):0;
  if(!lexiconCache.has(bucket))lexiconCache.set(bucket,getJSON(`./data/lexicon/${bucket}.json`).catch(e=>{lexiconCache.delete(bucket);throw e;}));
  const shard=await lexiconCache.get(bucket);return shard[key]||shard[key.split(' ')[0]]||null;
}
function studySection(title,content){return `<section class="study-section"><h3 class="study-label">${escape(title)}</h3>${content}</section>`;}
function parseHTML(word,dicts){
  const parse=parseMorph(word.morph);const pieces=(word.segmented||word.text).split('/');const keys=lemmaKeys(word.lemma);
  return parse.segments.map((segment,index)=>{
    const dictionaryEntry=dicts.get(keys[index]);const meaning=dictionaryEntry?.bdbGloss||dictionaryEntry?.gloss;
    const title=cap(segment.type||segment.partOfSpeech);const description=[segment.stem,segment.conjugation,segment.person,segment.gender,segment.number,segment.state].filter(Boolean).map(cap).join(' · ');
    return `<div class="parsing-item"><div class="parsing-heading"><strong>${escape(title)}</strong><span class="hebrew" lang="he" dir="rtl">${escape(shownHebrew(pieces[index]||''))}</span></div>${description?`<div class="parsing-detail">${escape(description)}</div>`:''}${meaning&&parse.segments.length>1?`<div class="parsing-detail">${escape(meaning)}</div>`:''}</div>`;
  }).join('')+`<div class="morph-code">OSHB ${escape(word.morph)}</div>`;
}
function analysisHTML(word,entry,dicts,index=0){
  const parse=parseMorph(word.morph);const main=parse.main;const lemma=entry?.bdbLemma||entry?.lemma||'';
  const title=entry?.bdbGloss||entry?.gloss||'Dictionary entry';
  let html=index?'<div class="additional-analysis">':'';
  if(index)html+=`<p class="word-transliteration">Additional word component</p><div class="hebrew selected-form" lang="he" dir="rtl">${escape(shownHebrew(word.text))}</div>`;
  html+=`<h3 class="word-meaning">${escape(title)}</h3>`;
  if(entry?.transliteration)html+=`<p class="word-transliteration">${escape(entry.bdbTransliteration||entry.transliteration)}</p>`;
  html+=`<div class="word-badges"><span class="word-badge accent">${escape(parse.language||entry?.language||'Hebrew')}</span>${main?`<span class="word-badge">${escape(cap(main.type||main.partOfSpeech))}</span>`:''}${main?.stem?`<span class="word-badge">${escape(main.stem)}</span>`:''}</div>`;
  if(entry?.root){
    const n=entry.root.replace(/[^\u05D0-\u05EA]/g,'').length;
    html+=`<div class="root-overview"><span>Root</span><span class="hebrew" dir="rtl" lang="he">${escape(entry.root)}</span><small>${n>=2&&n<=4?`${n} consonants`:''}${entry.rootNote?' · proposed':''}</small></div>`;
  }else html+='<p class="root-unavailable">Root: not identified in the lexical source.</p>';
  html+=studySection('Grammatical parsing',parseHTML(word,dicts));  html+=studySection('Dictionary form',`<div class="lemma-row"><span class="hebrew" dir="rtl" lang="he">${escape(lemma)}</span><span class="strong-id">${escape(word.strong||dictionaryKey(word))}</span></div>${entry?.definition?`<p>${escape(entry.definition)}</p>`:'<p>Definition not available in the source.</p>'}${entry?.usage?`<details class="usage-detail"><summary>KJV dictionary usage</summary><p class="source-note">${escape(entry.usage)}</p></details>`:''}`);

  if(entry?.root){
    const consonants=entry.root.replace(/[^\u05D0-\u05EA]/g,'');
    const countLabel={2:'biliteral',3:'triliteral',4:'quadriliteral'}[consonants.length]||'lexical';
    html+=studySection('Root & source',`<p class="root-status">${escape(entry.rootSource||'Documented in the Hebrew Lexicon')} · ${escape(countLabel)}.</p>${entry.rootNote?`<p class="root-status">${escape(entry.rootNote)}</p>`:''}`);
  }
  if(index)html+='</div>';return html;
}
async function studyWord(vi,ti){
  const token=state.chapter?.verses[vi]?.tokens[ti];if(!token||token.kind!=='word')return;
  const seq=++state.wordRequest;state.selection={vi,ti};highlightSelection();$('#word-panel').classList.add('has-selection');document.body.classList.add('word-open');$('#close-word').hidden=false;
  $('#word-content').innerHTML=`<div class="word-context">${escape(state.book.name)} ${state.chapterNo}:${state.chapter.verses[vi].n}</div><div class="selected-form hebrew" lang="he" dir="rtl">${escape(shownHebrew(token.t))}</div><p class="loading-label">Opening word study…</p>`;$('#word-content').scrollTop=0;
  if(mobile())setTimeout(()=>{const selected=$('.hebrew-word.selected');if(selected){const r=selected.getBoundingClientRect();const limit=$('#word-panel').getBoundingClientRect().top;if(r.bottom>limit-15)window.scrollBy({top:r.bottom-limit+35,behavior:'smooth'});}},60);
  let html=`<div class="word-context">${escape(state.book.name)} ${state.chapterNo}:${state.chapter.verses[vi].n}</div><div class="selected-form hebrew" lang="he" dir="rtl">${escape(shownHebrew(token.t))}</div>`;
  try{
    if(token.a?.length){
      const keys=[...new Set(token.a.flatMap(w=>[dictionaryKey(w),...lemmaKeys(w.lemma)]).filter(Boolean))];const records=await Promise.all(keys.map(async key=>[key,await dictionary(key)]));if(seq!==state.wordRequest)return;const dicts=new Map(records);
      token.a.forEach((word,index)=>{html+=analysisHTML(word,dicts.get(dictionaryKey(word)),dicts,index);});
    }else{
      html+='<h3 class="word-meaning">Textual variant</h3><p class="study-warning">This Sefaria reading could not be matched confidently to the morphology source. Meaning, parsing, and root are left unassigned for this occurrence.</p>';
    }
    if(token.written)html+=studySection('Reading & written form',`<p>The text displays the <em>qere</em> (reading form). The <em>ketiv</em> (written form) is <span class="hebrew written-form" dir="rtl" lang="he">${escape(token.written)}</span>.</p>`);
    if(token.alignmentNote)html+=`<p class="study-warning">${escape(token.alignmentNote)}</p>`;
    if(token.note)html+=studySection('Text note',`<p dir="auto">${escape(noteText(token.note))}</p>`);
    html+='<p class="source-attribution">Dictionary meanings describe the lexical entry; prefixes and inflection are shown in the parsing. Sources: <a href="https://github.com/openscriptures/morphhb" target="_blank" rel="noopener">OSHB</a> · <a href="https://github.com/openscriptures/HebrewLexicon" target="_blank" rel="noopener">Strong’s / BDB</a>.</p>';
    if(seq===state.wordRequest){$('#word-content').innerHTML=html;$('#word-content').scrollTop=0;}
  }catch{
    if(seq===state.wordRequest){$('#word-content').innerHTML=html+'<p class="study-warning">The dictionary could not be loaded. Check your connection, then tap the word again.</p>';}
  }
}
function closeStudy(restoreFocus=true){
  state.wordRequest++;const selected=$('.hebrew-word.selected');state.selection=null;highlightSelection();$('#word-panel').classList.remove('has-selection');document.body.classList.remove('word-open');$('#close-word').hidden=true;$('#word-content').innerHTML=emptyStudy;if(restoreFocus)selected?.focus({preventScroll:true});
}
function showAbout(){setLibrary(false);$('#about').open=true;$('#about').scrollIntoView({behavior:'smooth',block:'start'});}

$('#theme-toggle').addEventListener('click',()=>{prefs.theme=prefs.theme==='light'?'dark':'light';applyPrefs();});
$('#settings-toggle').addEventListener('click',()=>{const open=$('#preferences').hidden;$('#preferences').hidden=!open;$('#settings-toggle').setAttribute('aria-expanded',String(open));if(open)window.scrollTo({top:0,behavior:'smooth'});});
$('#close-preferences').addEventListener('click',()=>{$('#preferences').hidden=true;$('#settings-toggle').setAttribute('aria-expanded','false');$('#settings-toggle').focus();});
$('#font-smaller').addEventListener('click',()=>{prefs.size=Math.max(24,prefs.size-2);applyPrefs();});
$('#font-larger').addEventListener('click',()=>{prefs.size=Math.min(48,prefs.size+2);applyPrefs();});
$('#show-english').addEventListener('change',event=>{prefs.english=event.target.checked;applyPrefs();});
$('#show-colors').addEventListener('change',event=>{prefs.colors=event.target.checked;applyPrefs();});
$('#show-accents').addEventListener('change',event=>{prefs.accents=event.target.checked;applyPrefs();renderVerses();if(state.selection)studyWord(state.selection.vi,state.selection.ti);});
$('#library-toggle').addEventListener('click',()=>setLibrary(!document.body.classList.contains('library-open')));
$('#book-search').addEventListener('input',renderLibrary);
$('#books-tab').addEventListener('click',()=>setTab('books'));$('#saved-tab').addEventListener('click',()=>setTab('saved'));
$('#chapter-select').addEventListener('change',event=>navigate(state.book.id,Number(event.target.value)));
$('#verse-select').addEventListener('change',event=>scrollVerse(Number(event.target.value)));
$('#prev-chapter').addEventListener('click',()=>moveChapter(-1));$('#bottom-prev').addEventListener('click',()=>moveChapter(-1));$('#next-chapter').addEventListener('click',()=>moveChapter(1));$('#bottom-next').addEventListener('click',()=>moveChapter(1));
$('#close-word').addEventListener('click',()=>closeStudy());
$('#bookmark').addEventListener('click',()=>toggleBookmark());
$('#source-link').addEventListener('click',showAbout);$('#legend-help').addEventListener('click',showAbout);
window.addEventListener('hashchange',route);
document.addEventListener('keydown',event=>{if(event.key==='Escape'){if(!$('#preferences').hidden){$('#preferences').hidden=true;$('#settings-toggle').setAttribute('aria-expanded','false');}setLibrary(false);if(state.selection)closeStudy();}});
$('.skip-link').addEventListener('click',event=>{event.preventDefault();$('#reading').focus();$('#reading').scrollIntoView({behavior:'smooth'});});
applyPrefs();updateBookmarks();
try{
  state.catalog=await getJSON('./data/catalog.json');
  setupBookmarkTransfer({readerId:'miqra',readerName:'Miqra',mount:$('#bookmark-transfer'),getBookmarks:()=>state.bookmarks,getCatalog:()=>state.catalog,applyBookmarks:items=>{state.bookmarks=items;bookmarkStorageAvailable=save('bookmarks',items);updateBookmarks();return bookmarkStorageAvailable;},notify});
  const totals=state.catalog.totals;
  $('#coverage-note').textContent=`This edition includes all ${totals.chapters.toLocaleString()} chapters and ${totals.verses.toLocaleString()} Hebrew verses, arranged as 39 separately navigable book entries (the traditional 24 books of the Tanakh). Matched word analysis covers ${(100*totals.analyzedWords/totals.words).toFixed(2)}% of displayed words; unmatched readings are labeled. Not every lexical entry has an identified root.`;
  renderLibrary();route();
}catch{
  $('#verses').setAttribute('aria-busy','false');$('#verses').innerHTML='<div class="reader-error"><h2>The library could not be opened.</h2><p>Please check your connection and reload this page.</p><button class="compact-button primary" id="reload-reader">Reload reader</button></div>';$('#reload-reader').addEventListener('click',()=>location.reload());
}
