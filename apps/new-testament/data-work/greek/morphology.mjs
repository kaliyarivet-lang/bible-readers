/** MorphGNT/SBLGNT parsing decoder.
 * Source codes: https://github.com/morphgnt/sblgnt/blob/master/README.md
 * Morphological data: James K. Tauber and MorphGNT contributors, CC BY-SA 3.0.
 * Only encoded features are returned. No tense, case, gender or person is guessed.
 */
const POS={
 'A-':'adjective','C-':'conjunction','D-':'adverb','I-':'interjection',
 'N-':'noun','P-':'preposition','RA':'definite article','RD':'demonstrative pronoun',
 'RI':'interrogative / indefinite pronoun','RP':'personal pronoun','RR':'relative pronoun',
 'V-':'verb','X-':'particle'
};
const MAPS={
 person:{'1':'first person','2':'second person','3':'third person'},
 tense:{P:'present',I:'imperfect',F:'future',A:'aorist',X:'perfect',Y:'pluperfect'},
 voice:{A:'active',M:'middle',P:'passive'},
 mood:{I:'indicative',D:'imperative',S:'subjunctive',O:'optative',N:'infinitive',P:'participle'},
 case:{N:'nominative',G:'genitive',D:'dative',A:'accusative',V:'vocative'},
 number:{S:'singular',P:'plural'},
 gender:{M:'masculine',F:'feminine',N:'neuter'},
 degree:{C:'comparative',S:'superlative'}
};
const KEYS=['person','tense','voice','mood','case','number','gender','degree'];
const LABELS={person:'Person',tense:'Tense / form',voice:'Voice',mood:'Mood / form',case:'Case',number:'Number',gender:'Gender',degree:'Degree'};
const cap=s=>s?s[0].toUpperCase()+s.slice(1):'';
export function parseMorph(input={},posArgument=''){
 const morph=typeof input==='string'?input:input.morph||input.parsing||'';
 const pos=typeof input==='string'?posArgument:input.pos||'';
 const result={language:'Greek',code:morph,pos,partOfSpeech:POS[pos]||'unclassified',features:[]};
 KEYS.forEach((key,index)=>{const value=MAPS[key][morph[index]];if(value){result[key]=value;result.features.push({key,label:LABELS[key],value});}});
 result.isParticiple=result.mood==='participle';result.isInfinitive=result.mood==='infinitive';
 result.isFinite=result.partOfSpeech==='verb'&&!!result.mood&&!result.isParticiple&&!result.isInfinitive;
 result.description=[result.partOfSpeech,result.tense,result.voice,result.mood,result.person,result.case,result.number,result.gender,result.degree].filter(Boolean).map(cap).join(' · ');
 return result;
}
export const MORPHOLOGY_SOURCE='https://github.com/morphgnt/sblgnt';
export const GRAMMAR_HELP={
 'nominative':'Often marks the subject or a predicate noun.',
 'genitive':'Often expresses possession, relationship, source, or other connections.',
 'dative':'Often marks the recipient, means, or an associated person or thing.',
 'accusative':'Often marks the direct object; also used in several adverbial constructions.',
 'vocative':'Used to address someone or something directly.',
 'participle':'A verbal form that can function adjectivally or adverbially.',
 'infinitive':'A nonfinite verbal form, often translated with “to”.',
 'aorist':'A Greek tense-form commonly presenting an event as a whole; its time reference depends on the construction.',
 'middle':'A Greek voice category whose meaning depends on the verb and construction; it is not always reflexive.',
 'perfect':'A Greek tense-form often connecting a prior event with a resulting state.',
 'indicative':'The mood commonly used for statements and questions.',
 'subjunctive':'Used in several constructions involving possibility, purpose, exhortation, or other non-indicative senses.',
 'optative':'Used for wishes, potentiality, and some reported constructions.',
 'imperative':'The mood commonly used for commands or requests.'
};
