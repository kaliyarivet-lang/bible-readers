import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {
  BOOKMARK_FILE_FORMAT, BOOKMARK_FILE_VERSION, MAX_IMPORT_BYTES,
  BookmarkTransferError, normalizeBookmarks, parseBookmarkFile,
  createBookmarkExport, mergeBookmarkCollections, prepareBookmarkImport
} from '../shared/bookmark-transfer.mjs';

const specs = {
  miqra: {directory:'hebrew', first:'genesis'},
  koine: {directory:'new-testament', first:'matthew'},
  septuaginta: {directory:'lxx', first:'gen'}
};
for (const [readerId, spec] of Object.entries(specs)) {
  spec.options = {
    readerId,
    catalog: JSON.parse(fs.readFileSync(
      new URL('../apps/' + spec.directory + '/dist/data/catalog.json', import.meta.url), 'utf8'
    ))
  };
}
const date = new Date('2026-12-05T12:34:56.000Z');
const wrap = (reader, bookmarks, overrides = {}) => JSON.stringify({
  format: BOOKMARK_FILE_FORMAT, version: BOOKMARK_FILE_VERSION,
  reader, exportedAt: date.toISOString(), bookmarks, ...overrides
});
const errorCode = code => error => error instanceof BookmarkTransferError && error.code === code;

test('the module imports without a browser or DOM', () => {
  assert.equal(typeof globalThis.document, 'undefined');
  assert.equal(typeof globalThis.window, 'undefined');
});

test('all three real catalogs export and import chapter plus verse bookmarks', () => {
  for (const [readerId, spec] of Object.entries(specs)) {
    const source = [{book:spec.first, chapter:1}, {book:spec.first, chapter:'1', verse:'1'}];
    const payload = createBookmarkExport(source, spec.options, date);
    assert.equal(payload.format, BOOKMARK_FILE_FORMAT);
    assert.equal(payload.version, 1);
    assert.equal(payload.reader, readerId);
    assert.equal(payload.exportedAt, date.toISOString());
    assert.equal(payload.bookmarks.length, 2);
    assert.deepEqual(parseBookmarkFile(JSON.stringify(payload), spec.options), payload.bookmarks);
    assert.equal(typeof payload.bookmarks[1].verse, readerId === 'septuaginta' ? 'string' : 'number');
  }
});

test('canonical keys and names come from the catalog, not supplied fields', () => {
  const result = normalizeBookmarks([{
    book:'matthew', chapter:'2', verse:'3', key:'wrong/key', name:'<img src=x>', extra:'discard'
  }], specs.koine.options);
  assert.deepEqual(result, [{key:'matthew/2/3', book:'matthew', name:'Matthew', chapter:2, verse:3}]);
});

test('LXX lettered additions and unnumbered introduction retain exact string identifiers', () => {
  const records = [
    {book:'esg',chapter:1,verse:'1s'},
    {book:'sir',chapter:7,verse:'17a'},
    {book:'lam',chapter:1,verse:'intro',verseLabel:'Introduction'},
    {book:'gen',chapter:1,verse:1}
  ];
  const result = parseBookmarkFile(wrap('septuaginta', records), specs.septuaginta.options);
  assert.deepEqual(result.map(row => row.key), ['esg/1/1s','sir/7/17a','lam/1/intro','gen/1/1']);
  assert.deepEqual(result.map(row => row.verse), ['1s','17a','intro','1']);
  assert.equal(result[2].verseLabel, 'Introduction');
});

test('a wrapped file from another reader is rejected, including empty exports', () => {
  for (const destination of Object.keys(specs)) {
    for (const source of Object.keys(specs)) {
      if (source === destination) continue;
      assert.throws(() => parseBookmarkFile(wrap(source, []), specs[destination].options), errorCode('wrong-reader'));
    }
  }
});

test('legacy bare arrays use the same validation and preserve historical numeric types', () => {
  const hebrew = parseBookmarkFile(JSON.stringify([
    {book:'genesis',chapter:1}, {book:'genesis',chapter:'1',verse:'2'}
  ]), specs.miqra.options);
  assert.equal(hebrew[1].chapter, 1);
  assert.equal(hebrew[1].verse, 2);
  const nt = parseBookmarkFile(JSON.stringify([{book:'matthew',chapter:1,verse:3}]), specs.koine.options);
  assert.equal(nt[0].verse, 3);
  assert.throws(() => parseBookmarkFile(JSON.stringify([{book:'matthew',chapter:1}]), specs.miqra.options), errorCode('invalid-reference'));
});

test('unsupported formats, versions and malformed JSON are rejected', () => {
  const options = specs.koine.options;
  for (const text of ['null','42','"text"','{}',wrap('koine', [], {format:'another-format'}),wrap('koine', [], {version:2}),wrap('koine', [], {version:'1'})]) {
    assert.throws(() => parseBookmarkFile(text, options), errorCode('unsupported-format'));
  }
  assert.throws(() => parseBookmarkFile('{', options), errorCode('invalid-json'));
  assert.throws(() => parseBookmarkFile(wrap('koine', null), options), errorCode('invalid-file'));
  assert.deepEqual(parseBookmarkFile('\uFEFF' + wrap('koine', []), options), []);
});

test('unknown books and invalid chapter or verse coordinates are rejected', () => {
  const invalid = [
    {book:'unknown',chapter:1}, {book:'matthew',chapter:0}, {book:'matthew',chapter:29},
    {book:'matthew',chapter:1.5}, {book:'matthew',chapter:'1x'},
    {book:'matthew',chapter:1,verse:0}, {book:'matthew',chapter:1,verse:26},
    {book:'matthew',chapter:1,verse:1.2}, {book:'matthew',chapter:1,verse:null},
    {book:'matthew',chapter:1,verse:'1a'}, {book:'matthew',chapter:1,verse:'intro'}
  ];
  for (const record of invalid) {
    assert.throws(() => parseBookmarkFile(wrap('koine',[record]), specs.koine.options), errorCode('invalid-reference'));
  }
  assert.throws(() => parseBookmarkFile(wrap('septuaginta',[{book:'esg',chapter:1,verse:'1j'}]), specs.septuaginta.options), errorCode('invalid-reference'));
  assert.throws(() => parseBookmarkFile(wrap('miqra',[{book:'genesis',chapter:1,verse:32}]), specs.miqra.options), errorCode('invalid-reference'));
});

test('catalog verse lists accept retained English-only New Testament verses', () => {
  const result = parseBookmarkFile(wrap('koine',[{book:'john',chapter:8,verse:1}]), specs.koine.options);
  assert.equal(result[0].key, 'john/8/1');
});

test('merge keeps existing order, deduplicates and separates chapter from verse bookmarks', () => {
  const options = specs.koine.options;
  const existing = [
    {book:'matthew',chapter:1},
    {book:'matthew',chapter:1,verse:1,verseLabel:'My saved label'}
  ];
  const incoming = [
    {book:'matthew',chapter:1},
    {book:'matthew',chapter:1,verse:'1',verseLabel:'Different label'},
    {book:'matthew',chapter:1,verse:2},
    {book:'matthew',chapter:'1',verse:'2'}
  ];
  const originals = JSON.stringify([existing, incoming]);
  const result = mergeBookmarkCollections(existing, incoming, options);
  assert.deepEqual(result.bookmarks.map(row => row.key), ['matthew/1','matthew/1/1','matthew/1/2']);
  assert.equal(result.bookmarks[1].verseLabel, 'My saved label');
  assert.equal(result.addedCount, 1);
  assert.equal(result.existingCount, 2);
  assert.equal(result.importedCount, 3);
  assert.equal(JSON.stringify([existing, incoming]), originals);
});

test('one invalid record rejects the entire proposed import and leaves input arrays untouched', () => {
  const existing = [{book:'matthew',chapter:1,verse:1}];
  const before = JSON.stringify(existing);
  const file = wrap('koine', [
    {book:'matthew',chapter:1,verse:2},
    {book:'matthew',chapter:999,verse:1}
  ]);
  assert.throws(() => prepareBookmarkImport(file, existing, specs.koine.options), errorCode('invalid-reference'));
  assert.equal(JSON.stringify(existing), before);
});

test('empty imports preserve existing bookmarks and corrupt existing data blocks merging', () => {
  const existing = [{book:'genesis',chapter:1}];
  const result = prepareBookmarkImport(wrap('miqra',[]), existing, specs.miqra.options);
  assert.equal(result.addedCount, 0);
  assert.deepEqual(result.bookmarks, normalizeBookmarks(existing, specs.miqra.options));
  assert.throws(() => prepareBookmarkImport(wrap('miqra',[]), [{book:'missing',chapter:1}], specs.miqra.options), errorCode('invalid-reference'));
});

test('optional display labels are bounded and require a valid verse', () => {
  const base = {book:'lam',chapter:1,verse:'intro'};
  const options = specs.septuaginta.options;
  assert.equal(Object.hasOwn(normalizeBookmarks([{...base,verseLabel:undefined}], options)[0], 'verseLabel'), false);
  assert.equal(normalizeBookmarks([{...base,verseLabel:'  Introduction  '}], options)[0].verseLabel, 'Introduction');
  for (const verseLabel of ['', 'x'.repeat(121), 'bad\nlabel', '\u202Espoof', 3]) {
    assert.throws(() => normalizeBookmarks([{...base,verseLabel}], options), errorCode('invalid-reference'));
  }
  assert.throws(() => normalizeBookmarks([{book:'lam',chapter:1,verseLabel:'Intro'}], options), errorCode('invalid-reference'));
});

test('import byte limits include multibyte text', () => {
  assert.throws(() => parseBookmarkFile(' '.repeat(MAX_IMPORT_BYTES + 1), specs.koine.options), errorCode('file-too-large'));
  assert.throws(() => parseBookmarkFile('ש'.repeat(MAX_IMPORT_BYTES / 2 + 1), specs.miqra.options), errorCode('file-too-large'));
});

test('extra object properties never enter canonical bookmarks', () => {
  const input = JSON.parse('[{"book":"matthew","chapter":1,"__proto__":{"polluted":true},"name":"unexpected"}]');
  const result = normalizeBookmarks(input, specs.koine.options);
  assert.deepEqual(Object.keys(result[0]), ['key','book','name','chapter']);
  assert.equal({}.polluted, undefined);
});
