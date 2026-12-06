/** Readable OSHB morphology. Data/terminology: Open Scriptures Hebrew Bible,
 * CC BY 4.0, https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html.
 * Unknown features remain unspecified; no grammatical analysis is inferred.
 */
const POS = {A:'adjective', C:'conjunction', D:'adverb', N:'noun', P:'pronoun', R:'preposition', S:'suffix', T:'particle', V:'verb'};
const TYPES = {
  A:{a:'adjective', c:'cardinal number', g:'gentilic adjective', o:'ordinal number'},
  N:{c:'common noun', g:'gentilic noun', p:'proper name'},
  P:{d:'demonstrative pronoun', f:'indefinite pronoun', i:'interrogative pronoun', p:'personal pronoun', r:'relative pronoun'},
  R:{d:'preposition with definite article'},
  S:{d:'directional he', h:'paragogic he', n:'paragogic nun', p:'pronominal suffix'},
  T:{a:'affirmation particle', d:'definite article', e:'exhortation particle', i:'interrogative particle', j:'interjection', m:'demonstrative particle', n:'negative particle', o:'direct object marker', r:'relative particle'}
};
const STEMS = {
  H:{q:'Qal',N:'Niphal',p:'Piel',P:'Pual',h:'Hiphil',H:'Hophal',t:'Hithpael',o:'Polel',O:'Polal',r:'Hithpolel',m:'Poel',M:'Poal',k:'Palel',K:'Pulal',Q:'Qal passive',l:'Pilpel',L:'Polpal',f:'Hithpalpel',D:'Nithpael',j:'Pealal',i:'Pilel',u:'Hothpaal',c:'Tiphil',v:'Hishtaphel',w:'Nithpalel',y:'Nithpoel',z:'Hithpoel'},
  A:{q:'Peal',Q:'Peil',u:'Hithpeel',p:'Pael',P:'Ithpaal',M:'Hithpaal',a:'Aphel',h:'Haphel',s:'Saphel',e:'Shaphel',H:'Hophal',i:'Ithpeel',t:'Hishtaphel',v:'Ishtaphel',w:'Hithaphel',o:'Polel',z:'Ithpoel',r:'Hithpolel',f:'Hithpalpel',b:'Hephal',c:'Tiphel',m:'Poel',l:'Palpel',L:'Ithpalpel',O:'Ithpolel',G:'Ittaphal'}
};
const CONJUGATIONS = {p:'perfect (qatal)',q:'sequential perfect (weqatal)',i:'imperfect (yiqtol)',w:'sequential imperfect (wayyiqtol)',h:'cohortative',j:'jussive',v:'imperative',r:'active participle',s:'passive participle',a:'infinitive absolute',c:'infinitive construct'};
const PERSON = {'1':'first person','2':'second person','3':'third person'};
const GENDER = {b:'both genders',c:'common gender',f:'feminine',m:'masculine'};
const NUMBER = {d:'dual',p:'plural',s:'singular'};
const STATE = {a:'absolute',c:'construct',d:'determined'};
const capitalize = str => str ? str[0].toUpperCase() + str.slice(1) : '';

function parseSegment(code, languageCode) {
  const pos = code[0];
  const result = {code,partOfSpeech:POS[pos] || 'unclassified'};
  const assign = (key, map, value) => { if (map[value]) result[key] = map[value]; };
  if (pos === 'V') {
    assign('stem',STEMS[languageCode] || STEMS.H,code[1]);
    assign('conjugation',CONJUGATIONS,code[2]);
    if ('rs'.includes(code[2] || '!')) {
      assign('gender',GENDER,code[3]);
      assign('number',NUMBER,code[4]);
      assign('state',STATE,code[5]);
    } else if (!'ac'.includes(code[2] || '!')) {
      assign('person',PERSON,code[3]);
      assign('gender',GENDER,code[4]);
      assign('number',NUMBER,code[5]);
    }
  } else {
    if (TYPES[pos]) assign('type',TYPES[pos],code[1]);
    if (pos === 'N' || pos === 'A') {
      assign('gender',GENDER,code[2]);
      assign('number',NUMBER,code[3]);
      assign('state',STATE,code[4]);
    } else if (pos === 'P' || pos === 'S') {
      assign('person',PERSON,code[2]);
      assign('gender',GENDER,code[3]);
      assign('number',NUMBER,code[4]);
    }
  }
  result.description = [capitalize(result.type || result.partOfSpeech),result.stem,result.conjugation,result.person,result.gender,result.number,result.state].filter(Boolean).join(' · ');
  return result;
}

export function parseMorph(code = '') {
  if (!code) return {code:'',language:'',segments:[],description:'Morphology not supplied',main:null};
  const languageCode = /^[HA]/.test(code) ? code[0] : 'H';
  const body = /^[HA]/.test(code) ? code.slice(1) : code;
  const segments = body.split('/').filter(Boolean).map(c=>parseSegment(c,languageCode));
  const main = segments.find(s=>['noun','verb','adjective','pronoun','adverb'].includes(s.partOfSpeech)) || segments.find(s=>s.partOfSpeech !== 'suffix') || segments[0] || null;
  return {code,language:languageCode==='A'?'Aramaic':'Hebrew',segments,description:segments.map(s=>s.description).join(' + '),main};
}

/** Keys for every lexical segment, including inseparable prefixes. */
export function lemmaKeys(lemma = '') {
  return lemma.split('/').filter(Boolean).map(s=>/^\d/.test(s)?'H'+s.trim().replace(/\s+/g,' '):s.trim());
}

/** The base dictionary word corresponding to an OSHB word record. */
export function dictionaryKey(word) {
  if (word?.strong) return word.strong;
  return lemmaKeys(word?.lemma || '').find(k=>k.startsWith('H')) || lemmaKeys(word?.lemma || '')[0] || '';
}

export const MORPHOLOGY_SOURCE = 'https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html';
