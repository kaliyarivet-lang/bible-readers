import {parseMorph, GRAMMAR_HELP} from './morphology.mjs';
import {setupBookmarkTransfer} from './bookmark-transfer.mjs';

const $ = (selector, root=document) => root.querySelector(selector);
const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
const escape = (value='') => String(value).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function noteText(note){if(typeof note==='string')return note;return note?.text||note?.note||'';}
const cap = (s='') => s ? s[0].toUpperCase()+s.slice(1) : '';
const stored = (key, fallback) => {try{return JSON.parse(localStorage.getItem('septuaginta:'+key)) ?? fallback;}catch{return fallback;}};
const save = (key, value) => {try{localStorage.setItem('septuaginta:'+key, JSON.stringify(value));return true;}catch{return false;}};
const mobile = () => window.matchMedia('(max-width:720px)').matches;
const prefs = Object.assign({size:mobile()?27:29,english:true,editorial:false,theme:document.documentElement.dataset.theme||'light'},stored('preferences',{}));
prefs.size = Math.max(22,Math.min(44,Number(prefs.size)||29));
const state = {catalog:null,book:null,chapter:null,chapterNo:1,selection:null,request:0,wordRequest:0,bookmarks:stored('bookmarks',[]),tab:'books'};
if(!Array.isArray(state.bookmarks)) state.bookmarks=[];
const chapterCache = new Map();
const lexiconCache = new Map();
let toastTimer;
let requestedVerse=null;
const emptyStudy = $('#word-content').innerHTML;

function notify(message){clearTimeout(toastTimer);$('#toast').textContent=message;$('#toast').hidden=false;toastTimer=setTimeout(()=>$('#toast').hidden=true,2700);}
async function getJSON(url){const response=await fetch(url);if(!response.ok) throw new Error(`Unable to load ${url} (${response.status}).`);return response.json();}
function shownGreek(s){return s;}
function applyPrefs(){
  document.documentElement.style.setProperty('--greek-size',prefs.size+'px');
  document.documentElement.dataset.theme=prefs.theme;
  document.body.classList.toggle('no-english',!prefs.english);
  $('#show-english').checked=prefs.english;
  $('#font-size-value').value=prefs.size;$('#font-size-value').textContent=prefs.size;
  $('#font-smaller').disabled=prefs.size<=22;$('#font-larger').disabled=prefs.size>=44;
  $('#theme-toggle').setAttribute('aria-label',prefs.theme==='dark'?'Switch to light theme':'Switch to dark theme');
  document.querySelector('meta[name=theme-color]').content=prefs.theme==='dark'?'#132224':'#f5f7f6';
  save('preferences',prefs);
}
function bookmarkKey(book=state.book?.id,chapter=state.chapterNo,verse){return `${book}/${chapter}${verse?'/'+verse:''}`;}
function bookmarkLabel(item){return `${item.name} ${item.chapter}${item.verse?':'+(item.verseLabel||item.verse):''}`;}
let bookmarkStorageAvailable=true;
const bookmarkIcon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M6 4h12v17l-6-4-6 4V4Z"/></svg>';
function commitBookmarks(items,message){
  state.bookmarks=items;bookmarkStorageAvailable=save('bookmarks',items);updateBookmarks();
  notify(bookmarkStorageAvailable?message:'Updated for this visit only. Browser storage is unavailable.');
}
function toggleBookmark(verse){
  if(!state.book)return;
  const key=bookmarkKey(state.book.id,state.chapterNo,verse),existing=state.bookmarks.some(b=>b.key===key);
  const item={key,book:state.book.id,name:state.book.name,chapter:state.chapterNo,...(verse?{verse,verseLabel:state.chapter?.verses.find(v=>String(v.n)===String(verse))?.nLabel}: {})};
  commitBookmarks(existing?state.bookmarks.filter(b=>b.key!==key):[...state.bookmarks,item],existing?`${bookmarkLabel(item)} bookmark removed`:`${bookmarkLabel(item)} bookmarked`);
}
function updateVerseBookmarks(){
  for(const button of $$('.verse-bookmark')){
    const verse=button.dataset.verse,isSaved=state.bookmarks.some(b=>b.key===bookmarkKey(state.book?.id,state.chapterNo,verse));
    const label=`${isSaved?'Remove bookmark for':'Bookmark'} ${state.book?.name} ${state.chapterNo}:${button.dataset.verseLabel||verse}`;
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
  const sections=[...new Set(state.catalog.books.map(book=>book.section))];let count=0;
  for(const name of sections){
    const books=state.catalog.books.filter(b=>b.section===name&&(!filter||`${b.name} ${b.gr} ${(b.aliases||[]).join(' ')}`.toLowerCase().includes(filter)));
    if(!books.length)continue;
    const group=document.createElement('section');group.className='book-group';
    const heading=document.createElement('h3');heading.className='book-group-title';heading.innerHTML=`<span>${escape(name)}</span>`;group.append(heading);
    for(const book of books){
      const button=document.createElement('button');button.className='book-item'+(book.id===state.book?.id?' active':'');button.dataset.book=book.id;button.setAttribute('aria-current',book.id===state.book?.id?'page':'false');button.innerHTML=`<span>${escape(book.name)}</span><span class="chapter-count">${book.chapters}</span>`;button.addEventListener('click',()=>navigate(book.id,book.id===state.book?.id?state.chapterNo:1));group.append(button);count++;
    }
    container.append(group);
  }
  if(!count)container.innerHTML='<p class="empty-saved">No matching book. Try an English or Greek name.</p>';
}
function setLibrary(open){document.body.classList.toggle('library-open',open);$('#library-toggle').setAttribute('aria-expanded',String(open));if(open){window.scrollTo({top:0,behavior:'instant'});(state.tab==='books'?$('#book-search'):$('#saved-tab')).focus();}}
function findBook(value){return state.catalog?.books.find(b=>b.id===value.toLowerCase()||b.name.toLowerCase()===value.toLowerCase());}
function route(){
  if(!state.catalog)return;
  let parts=[];try{parts=decodeURIComponent(location.hash.slice(1)).split('/');}catch{}
  const last=stored('place',{});
  const book=findBook(parts[0]||last.book||'gen')||state.catalog.books[0];
  const chapter=Math.max(1,Math.min(book.chapters,parseInt(parts[1]||last.chapter||1,10)||1));
  const labels=(book.verseNumbers?.[chapter-1]||[]).map(String);
  const requested=String(parts[2]!==undefined?parts[2]:(requestedVerse??labels[0]??'1'));
  const verse=labels.includes(requested)?requested:(labels[0]||'1');requestedVerse=null;
  if(state.book?.id===book.id&&state.chapterNo===chapter&&state.chapter){scrollVerse(verse);return;}
  loadChapter(book,chapter,verse,parts[2]!==undefined);
}
function navigate(book,chapter=1,verse){
  setLibrary(false);requestedVerse=verse||null;
  const target=`#${book}/${chapter}${verse?'/'+verse:''}`;
  if(location.hash===target){if(state.book?.id===book&&state.chapterNo===chapter){scrollVerse(verse||'1');return;}route();}else location.hash=target;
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
  document.title=`${book.name} ${state.chapterNo} · Septuaginta`;
  $('#section-label').textContent=book.section;$('#book-label').textContent=book.name;$('#chapter-title').textContent=`${book.name} ${state.chapterNo}`;$('#chapter-greek-title').textContent=book.gr;$('#bottom-chapter').textContent=`${book.name} ${state.chapterNo}`;$('#book-edition-note').textContent=book.note||'';$('#book-edition-note').hidden=!book.note;
  $('#chapter-eyebrow').textContent=`THE SEPTUAGINT · ${book.section.toUpperCase()}`;
  $('#chapter-meta').textContent=`${book.verseNumbers?.[state.chapterNo-1]?.length||book.verseCounts[state.chapterNo-1]} verses · Greek Septuagint · Brenton`;
  const select=$('#chapter-select');select.replaceChildren();for(let i=1;i<=book.chapters;i++){const option=new Option(`Chapter ${i}`,i,false,i===state.chapterNo);select.add(option);}
  const verseSelect=$('#verse-select');verseSelect.replaceChildren();for(const n of (book.verseNumbers?.[state.chapterNo-1]||Array.from({length:book.verseCounts[state.chapterNo-1]},(_,i)=>i+1)))verseSelect.add(new Option(n,n));
  $('#prev-chapter').disabled=$('#bottom-prev').disabled=!adjacent(-1);$('#next-chapter').disabled=$('#bottom-next').disabled=!adjacent(1);
  renderLibrary();updateBookmarks();
}
async function loadChapter(book,chapter,verse='1',focusVerse=false){
  const seq=++state.request;state.book=book;state.chapterNo=chapter;state.chapter=null;closeStudy(false);updateHeading();
  $('#verses').setAttribute('aria-busy','true');$('#verses').innerHTML='<div class="reader-loading"><span class="loading-circle"></span><p>Opening the text…</p></div>';$('#chapter-end').hidden=true;
  window.scrollTo({top:0,behavior:'instant'});
  const key=`${book.id}/${chapter}`;
  try{
    let data=chapterCache.get(key);if(!data){data=await getJSON(`./data/chapters/${key}.json`);for(const verse of data.verses||[])for(const token of verse.tokens||[])if(token.analysisKey&&data.analysisIndex?.[token.analysisKey])Object.assign(token,data.analysisIndex[token.analysisKey]);chapterCache.set(key,data);}
    if(seq!==state.request)return;
    state.chapter=data;renderVerses();for(const option of $('#verse-select').options){const row=data.verses.find(v=>String(v.n)===option.value);if(row?.nLabel||row?.verseLabel)option.textContent=row.nLabel||row.verseLabel;}save('place',{book:book.id,chapter});$('#chapter-end').hidden=false;if(data.verses?.every(v=>v.noteOnly))$('#chapter-meta').textContent='Source numbering note · Greek Septuagint · Brenton';
    if(String(verse)!==String(book.verseNumbers?.[chapter-1]?.[0]||'1')||focusVerse)requestAnimationFrame(()=>scrollVerse(verse));
  }catch(error){
    if(seq!==state.request)return;
    $('#verses').innerHTML='<div class="reader-error"><h2>The chapter could not be opened.</h2><p>Please check your connection and try again. Your saved place is still here.</p><button id="retry-chapter" class="compact-button primary">Try again</button></div>';
    $('#retry-chapter').addEventListener('click',()=>loadChapter(book,chapter,verse));
  }finally{if(seq===state.request)$('#verses').setAttribute('aria-busy','false');}
}
function refLabel(ref){return `${ref.book} ${ref.chapter}:${ref.verse}${ref.part||''}`;}
function englishRefNeeded(english,n){return english.note||english.refs?.length!==1||english.refs?.some(ref=>ref.book!==state.book.name||Number(ref.chapter)!==state.chapterNo||String(ref.verse)!==String(n)||ref.part);}
function renderVerses(){
  if(!state.chapter)return;const container=$('#verses');const fragment=document.createDocumentFragment();
  const headings=state.chapter.headingsEnglish||[];
  function addHeadings(before){for(const heading of headings.filter(h=>(h.before??null)===before)){const h=document.createElement('h2');h.className='source-chapter-heading verse-english';h.textContent=noteText(heading);fragment.append(h);}}
  addHeadings(null);
  state.chapter.verses.forEach((verse,vi)=>{
    addHeadings(String(verse.n));
    const article=document.createElement('article');article.className='verse';article.id=`verse-${verse.n}`;article.setAttribute('aria-label',`${state.book.name} ${state.chapterNo}:${verse.n}`);
    if(verse.noteOnly){article.classList.add('note-only');const note=document.createElement('div');note.className='chapter-source-note';note.innerHTML='<h3>Source numbering note</h3>';for(const item of verse.notes||[]){const p=document.createElement('p');p.textContent=noteText(item);note.append(p);}article.append(note);fragment.append(article);return;}
    const number=document.createElement('a');number.className='verse-number';number.href=`#${state.book.id}/${state.chapterNo}/${verse.n}`;number.title=verse.nLabel||verse.verseLabel||String(verse.n);number.textContent=(String(verse.n)==='intro'?'Intro':verse.nLabel||verse.verseLabel)||(/^\d+$/.test(String(verse.n))?String(verse.n).padStart(2,'0'):String(verse.n));number.setAttribute('aria-label',`Link to verse ${verse.n}`);
    const actions=document.createElement('div');actions.className='verse-actions';
    const verseBookmark=document.createElement('button');verseBookmark.type='button';verseBookmark.className='verse-bookmark';verseBookmark.dataset.verse=verse.n;verseBookmark.dataset.verseLabel=verse.nLabel||verse.verseLabel||verse.n;verseBookmark.innerHTML=bookmarkIcon;verseBookmark.addEventListener('click',()=>toggleBookmark(verse.n));actions.append(number,verseBookmark);
    const body=document.createElement('div');body.className='verse-body';const greek=document.createElement('div');greek.className='verse-greek greek';greek.dir='ltr';greek.lang='grc';
    (verse.tokens||[]).forEach((token,ti)=>{
      if(token.kind==='word'){
        const button=document.createElement('button');button.className='greek-word';button.type='button';button.textContent=token.t;button.dataset.v=vi;button.dataset.t=ti;button.setAttribute('aria-label',`Study ${token.t}`);button.setAttribute('aria-pressed','false');button.addEventListener('click',()=>studyWord(vi,ti));greek.append(button);
      }else if(token.editorial){
        if(prefs.editorial){const mark=document.createElement('span');mark.className='editorial-mark';mark.textContent=token.t;mark.title='Source editorial sign';greek.append(mark);}
      }else greek.append(document.createTextNode(token.t));
    });
    if(!(verse.tokens||[]).some(t=>t.kind==='word')){greek.className='source-omission';greek.lang='en';greek.textContent='This passage is not present in the selected Greek edition.';}
    body.append(greek);
    if(verse.english?.text){
      const english=document.createElement('p');english.className='verse-english';english.textContent=verse.english.text;body.append(english);
      if(englishRefNeeded(verse.english,verse.n)){
        const reference=document.createElement('span');reference.className='verse-ref';reference.textContent='Brenton '+(verse.english.refs||[]).map(refLabel).join(' · ');body.append(reference);
      }
      if(verse.english.note){const note=document.createElement('p');note.className='verse-translation-note';note.textContent=verse.english.note;body.append(note);}
    }else{const english=document.createElement('p');english.className='verse-english source-omission';english.textContent='No separate corresponding verse in the Brenton edition.';body.append(english);}
    if(verse.notes?.length){
      const details=document.createElement('details');details.className='verse-notes';const summary=document.createElement('summary');summary.textContent='Edition note';details.append(summary);const contents=document.createElement('div');contents.className='verse-note-content';for(const note of verse.notes){const p=document.createElement('p');p.textContent=noteText(note);contents.append(p);}details.append(contents);body.append(details);
    }
    article.append(actions,body);fragment.append(article);
  });container.replaceChildren(fragment);highlightSelection();updateVerseBookmarks();
}
function highlightSelection(){
  $$('.greek-word.selected').forEach(el=>{el.classList.remove('selected');el.setAttribute('aria-pressed','false');});
  if(state.selection){const button=$(`.greek-word[data-v="${state.selection.vi}"][data-t="${state.selection.ti}"]`);if(button){button.classList.add('selected');button.setAttribute('aria-pressed','true');}}
}
function scrollVerse(n){const el=$('#verse-'+n);if(el){$('#verse-select').value=n;el.scrollIntoView({behavior:'smooth',block:'start'});}}
async function dictionary(key){
  if(!key)return null;const lsj=key.match(/^LSJ(\d+)/),numeric=key.match(/^G(\d+)/);const bucket=lsj?'lsj-'+Math.floor(Number(lsj[1])/1000):numeric?Math.floor(Number(numeric[1])/200):0;
  if(!lexiconCache.has(bucket))lexiconCache.set(bucket,getJSON(`./data/lexicon/${bucket}.json`).catch(e=>{lexiconCache.delete(bucket);throw e;}));
  const shard=await lexiconCache.get(bucket);return shard[key]||null;
}
function studySection(title,content){return `<section class="study-section"><h3 class="study-label">${escape(title)}</h3>${content}</section>`;}
function shortGloss(value=''){
  const parts=String(value).split(';'),first=parts.slice(0,3).join(';').trim();
  if(first.length>160)return first.slice(0,157).replace(/\s+\S*$/,'')+'…';
  return first+(parts.length>3?'; …':'');
}
function analysisOptions(token){
  if(Array.isArray(token.analyses))return token.analyses;
  return token.lemma&&token.morph?[token]:[];
}
function grammarCard(analysis,word){
  const parse=parseMorph(analysis);
  let html=`<div class="grammar-main"><strong>${escape(cap(parse.partOfSpeech||analysis.pos||'Analysis'))}</strong><span class="greek" lang="grc">${escape(analysis.lemma||word)}</span></div>`;
  if(parse.features?.length)html+='<dl class="grammar-pairs">'+parse.features.map(f=>`<dt>${escape(f.label)}</dt><dd>${escape(cap(f.value))}</dd>`).join('')+'</dl>';
  else html+='<p class="source-note">No additional inflectional features are supplied for this analysis.</p>';
  if(parse.dialect)html+=`<p class="source-note">Dialect noted by the analyzer: ${escape(parse.dialect)}.</p>`;
  const tips=[parse.case,parse.mood,parse.tense,parse.voice].filter((v,i,a)=>v&&GRAMMAR_HELP[v]&&a.indexOf(v)===i);
  if(tips.length)html+=`<details class="grammar-guide"><summary>What do these terms mean?</summary>${tips.map(t=>`<p><strong>${escape(cap(t))}.</strong> ${escape(GRAMMAR_HELP[t])}</p>`).join('')}</details>`;
  const source=analysis.sourceName||parse.sourceName||analysis.source||'';
  if(source||parse.code||analysis.morph)html+=`<div class="morph-code">${escape(source)}${parse.code||analysis.morph?' · '+escape(parse.code||analysis.morph):''}</div>`;
  if(analysis.alsoAttestedBy?.length)html+=`<p class="source-note">Also attested by ${escape(analysis.alsoAttestedBy.map(item=>typeof item==='string'?item:[item.source,item.sourceRef].filter(Boolean).join(' · ')).join('; '))}.</p>`;
  if(parse.note)html+=`<p class="source-note">${escape(parse.note)}</p>`;
  return html;
}
function grammarHTML(token){
  const options=analysisOptions(token);
  let html='';
  if(!options.length)html='<p class="source-note">No complete grammatical analysis is available for this form in the matched sources.</p>';
  else if(options.length===1)html=grammarCard(options[0],token.t);
  else{
    html=`<p class="analysis-intro">The sources suggest ${options.length} analyses for this spelling. Context determines which one applies.</p>`;
    html+=options.map(a=>{const p=parseMorph(a);const desc=p.description||[a.pos,a.morph].filter(Boolean).join(' · ');return `<details class="analysis-option"><summary><span class="greek" lang="grc">${escape(a.lemma||token.t)}</span><span>${escape(desc)}${a.dialect?' · '+escape(a.dialect):''}</span></summary>${grammarCard(a,token.t)}</details>`;}).join('');
  }
  if(token.analysisNote)html+=`<p class="source-note">${escape(token.analysisNote)}</p>`;
  if(token.analysisSource)html+=`<p class="source-attribution">Source: ${escape(token.analysisSource)}.</p>`;
  if(token.analysisHints?.length)html+=`<details class="analysis-provenance"><summary>Limited source hints</summary><p>These source hints may omit other possible forms. They are not a complete or contextually verified analysis.</p>${token.analysisHints.map(a=>grammarCard(a,token.t)).join('')}</details>`;
  return html;
}
function dictionaryHTML(entry,index,alternatives){
  if(!entry)return '<p class="source-note">No dictionary entry is available.</p>';
  let html=alternatives?`<p class="lexical-alternative">Lexical alternative ${index+1}</p>`:'';
  if(alternatives)html+=`<p class="alternative-gloss">${escape(entry.gloss||'')}</p>`;
  html+=`<div class="lemma-row"><span class="greek" lang="grc">${escape(entry.citation||entry.lemma)}</span><span class="strong-id">${escape(entry.strong||'')}</span></div>`;
  if(entry.definition)html+=`<p>${escape(entry.definition)}</p>`;
  if(entry.definitionNote)html+=`<p class="source-note">${escape(entry.definitionNote)}</p>`;
  if(entry.etymology)html+=`<p class="source-note">Derivation: ${escape(entry.etymology)}</p>`;
  html+=`<p class="dictionary-source">${entry.sourceUrl?`<a href="${escape(entry.sourceUrl)}" target="_blank" rel="noopener">${escape(entry.source||'Lexical source')}</a>`:escape(entry.source||'Lexical source')}</p>`;return html;
}
async function studyWord(vi,ti){
  const token=state.chapter?.verses[vi]?.tokens[ti];if(!token||token.kind!=='word')return;
  const seq=++state.wordRequest;state.selection={vi,ti};highlightSelection();$('#word-panel').classList.add('has-selection');document.body.classList.add('word-open');$('#close-word').hidden=false;
  const context=`<div class="word-context">${escape(state.book.name)} ${state.chapterNo}:${escape(state.chapter.verses[vi].nLabel||state.chapter.verses[vi].verseLabel||state.chapter.verses[vi].n)}</div><div class="selected-form greek" lang="grc">${escape(token.t)}</div>`;
  $('#word-content').innerHTML=context+'<p class="loading-label">Opening word study…</p>';$('#word-content').scrollTop=0;
  if(mobile())setTimeout(()=>{const selected=$('.greek-word.selected');if(selected){const r=selected.getBoundingClientRect();const limit=$('#word-panel').getBoundingClientRect().top;if(r.bottom>limit-15)window.scrollBy({top:r.bottom-limit+35,behavior:'smooth'});}},60);
  try{
    const link=token.lexicon||state.lexiconIndex?.[token.lemma]||{keys:[]};const keys=link.keys||[];
    const entries=(await Promise.all(keys.map(dictionary))).filter(Boolean);if(seq!==state.wordRequest)return;
    const options=analysisOptions(token),parse=parseMorph(options[0]||token),first=entries[0],ambiguous=entries.length>1;
    const lemmas=[...new Set([token.lemma,...options.map(a=>a.lemma)].filter(Boolean))];
    const posNames=[...new Set(options.map(a=>cap(parseMorph(a).partOfSpeech||a.pos)).filter(Boolean))];
    let html=context+`<h3 class="word-meaning">${escape(ambiguous?'Possible dictionary meanings':shortGloss(first?.gloss)||'Meaning not available')}</h3>`;
    if(ambiguous)html+=`<ul class="quick-meanings">${entries.slice(0,3).map(entry=>`<li><span class="greek" lang="grc">${escape(entry.lemma)}</span><span>${escape(shortGloss(entry.gloss)||'See dictionary entry')}</span></li>`).join('')}</ul>${entries.length>3?'<p class="source-note">More lexical alternatives appear below.</p>':''}`;
    if(first?.transliteration&&lemmas.length===1)html+=`<p class="word-transliteration">${escape(first.transliteration)}</p>`;
    html+=`<div class="word-badges"><span class="word-badge accent">Greek</span>${posNames.map(pos=>`<span class="word-badge">${escape(pos)}</span>`).join('')}${options.length>1?`<span class="word-badge">${options.length} possible analyses</span>`:''}</div>`;
    html+=`<div class="lemma-overview"><span>Dictionary form</span><span class="greek" lang="grc">${escape(lemmas.join(' · ')||'—')}</span></div>`;
    if(ambiguous||link.note)html+=`<p class="study-warning">${escape(link.note||'The available word analyses or lexical sources point to more than one dictionary entry. These are possible meanings, not a decision about the sense in this verse.')}</p>`;
    html+=studySection(options.length>1?'Possible grammatical analyses':'Possible grammatical analysis',grammarHTML(token));
    html+=studySection(ambiguous?'Dictionary entries':'Meaning & dictionary',entries.length?entries.map((entry,i)=>dictionaryHTML(entry,i,ambiguous)).join('<div class="lexical-divider"></div>'):'<p>A lexical definition is unavailable for this occurrence.</p>');
    if(first?.lemma&&lemmas.length===1&&first.lemma.normalize('NFC')!==lemmas[0].normalize('NFC'))html+='<p class="source-attribution">The dictionary prints its headword differently; lookup preserves accents and follows the documented matching method.</p>';
    if(token.normalized&&token.normalized!==token.t)html+=studySection('Lexicalized form',`<p class="normalized-form greek" lang="grc">${escape(token.normalized)}</p><p class="source-note">The analysis source may use a normalized spelling, lexical accent, or capitalization. The reading above preserves the printed form.</p>`);
    html+='<p class="source-attribution">Definitions give dictionary senses. The verse below the Greek uses Brenton’s English translation. Sources and analysis limitations are documented in About the texts.</p>';
    if(seq===state.wordRequest){$('#word-content').innerHTML=html;$('#word-content').scrollTop=0;}
  }catch{if(seq===state.wordRequest)$('#word-content').innerHTML=context+'<p class="study-warning">The dictionary could not be loaded. Check your connection, then tap the word again.</p>';}
}
function closeStudy(restoreFocus=true){
  state.wordRequest++;const selected=$('.greek-word.selected');state.selection=null;highlightSelection();$('#word-panel').classList.remove('has-selection');document.body.classList.remove('word-open');$('#close-word').hidden=true;$('#word-content').innerHTML=emptyStudy;if(restoreFocus)selected?.focus({preventScroll:true});
}
function showAbout(){setLibrary(false);$('#about').open=true;$('#about').scrollIntoView({behavior:'smooth',block:'start'});}

$('#theme-toggle').addEventListener('click',()=>{prefs.theme=prefs.theme==='light'?'dark':'light';applyPrefs();});
$('#settings-toggle').addEventListener('click',()=>{const open=$('#preferences').hidden;$('#preferences').hidden=!open;$('#settings-toggle').setAttribute('aria-expanded',String(open));if(open)window.scrollTo({top:0,behavior:'smooth'});});
$('#close-preferences').addEventListener('click',()=>{$('#preferences').hidden=true;$('#settings-toggle').setAttribute('aria-expanded','false');$('#settings-toggle').focus();});
$('#font-smaller').addEventListener('click',()=>{prefs.size=Math.max(22,prefs.size-2);applyPrefs();});
$('#font-larger').addEventListener('click',()=>{prefs.size=Math.min(44,prefs.size+2);applyPrefs();});
$('#show-english').addEventListener('change',event=>{prefs.english=event.target.checked;applyPrefs();});
$('#library-toggle').addEventListener('click',()=>setLibrary(!document.body.classList.contains('library-open')));
$('#book-search').addEventListener('input',renderLibrary);
$('#books-tab').addEventListener('click',()=>setTab('books'));$('#saved-tab').addEventListener('click',()=>setTab('saved'));
$('#chapter-select').addEventListener('change',event=>navigate(state.book.id,Number(event.target.value)));
$('#verse-select').addEventListener('change',event=>scrollVerse(event.target.value));
$('#prev-chapter').addEventListener('click',()=>moveChapter(-1));$('#bottom-prev').addEventListener('click',()=>moveChapter(-1));$('#next-chapter').addEventListener('click',()=>moveChapter(1));$('#bottom-next').addEventListener('click',()=>moveChapter(1));
$('#close-word').addEventListener('click',()=>closeStudy());
$('#bookmark').addEventListener('click',()=>toggleBookmark());
$('#source-link').addEventListener('click',showAbout);$('#edition-help').addEventListener('click',showAbout);
window.addEventListener('hashchange',route);
document.addEventListener('keydown',event=>{if(event.key==='Escape'){if(!$('#preferences').hidden){$('#preferences').hidden=true;$('#settings-toggle').setAttribute('aria-expanded','false');}setLibrary(false);if(state.selection)closeStudy();}});
$('.skip-link').addEventListener('click',event=>{event.preventDefault();$('#reading').focus();$('#reading').scrollIntoView({behavior:'smooth'});});
applyPrefs();updateBookmarks();
try{
  [state.catalog,state.lexiconIndex]=await Promise.all([getJSON('./data/catalog.json'),getJSON('./data/lemma-index.json')]);
  setupBookmarkTransfer({
    readerId:'septuaginta',readerName:'Septuaginta',mount:$('#bookmark-transfer'),
    getBookmarks:()=>state.bookmarks,getCatalog:()=>state.catalog,
    applyBookmarks:items=>{
      state.bookmarks=items;bookmarkStorageAvailable=save('bookmarks',items);updateBookmarks();
      return bookmarkStorageAvailable;
    },notify
  });
  const totals=state.catalog.totals;
  $('.library-count').textContent=`${state.catalog.books.length} books`;
  $('#coverage-note').textContent=`${totals.books||state.catalog.books.length} reading entries · ${totals.chapters.toLocaleString()} chapters · ${totals.words.toLocaleString()} Greek words. Source coverage and any unmatched analyses are documented in the full credits.`;
  renderLibrary();route();
}catch{
  $('#verses').setAttribute('aria-busy','false');$('#verses').innerHTML='<div class="reader-error"><h2>The library could not be opened.</h2><p>Please check your connection and reload this page.</p><button class="compact-button primary" id="reload-reader">Reload reader</button></div>';$('#reload-reader').addEventListener('click',()=>location.reload());
}
