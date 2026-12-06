/**
 * Browser-local bookmark backup and merging for the three Bible Readers.
 * Pure helpers below have no DOM side effects and are shared with the tests.
 */
export const BOOKMARK_FILE_FORMAT = 'bible-readers-bookmarks';
export const BOOKMARK_FILE_VERSION = 1;
export const MAX_IMPORT_BYTES = 4 * 1024 * 1024;
const MAX_RECORDS = 100000;
const MAX_VERSE_LABEL_LENGTH = 120;
const READERS = new Set(['miqra', 'koine', 'septuaginta']);

export class BookmarkTransferError extends Error {
  constructor(message, code = 'invalid-file') {
    super(message);
    this.name = 'BookmarkTransferError';
    this.code = code;
  }
}

function fail(message, code) {
  throw new BookmarkTransferError(message, code);
}

function isRecord(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function positiveInteger(value) {
  if (typeof value === 'string') {
    if (!/^[1-9]\d*$/.test(value)) return null;
    value = Number(value);
  }
  return Number.isSafeInteger(value) && value > 0 ? value : null;
}

function contextFor({readerId, catalog} = {}) {
  if (!READERS.has(readerId)) fail('This reader is not supported.', 'invalid-reader');
  if (!Array.isArray(catalog?.books) || !catalog.books.length) {
    fail('The book catalog is not ready. Let the reader finish loading and try again.', 'catalog-unavailable');
  }
  const books = new Map();
  for (const book of catalog.books) {
    if (!isRecord(book) || typeof book.id !== 'string' || typeof book.name !== 'string' ||
        !positiveInteger(book.chapters) || books.has(book.id)) {
      fail('The book catalog could not be validated.', 'catalog-unavailable');
    }
    books.set(book.id, book);
  }
  return {readerId, books};
}

function canonicalBookmark(record, index, context) {
  const label = 'Bookmark ' + (index + 1);
  if (!isRecord(record)) fail(label + ' must be a bookmark object.', 'invalid-reference');
  if (typeof record.book !== 'string' || !context.books.has(record.book)) {
    fail(label + ' references an unknown book in this reader.', 'invalid-reference');
  }
  const book = context.books.get(record.book);
  const chapter = positiveInteger(record.chapter);
  if (!chapter || chapter > book.chapters) {
    fail(label + ' has an invalid chapter.', 'invalid-reference');
  }
  const result = {key: book.id + '/' + chapter, book: book.id, name: book.name, chapter};
  const hasVerse = Object.prototype.hasOwnProperty.call(record, 'verse');
  if (hasVerse) {
    const sourceNumbers = book.verseNumbers?.[chapter - 1];
    let verse;
    if (context.readerId === 'septuaginta') {
      if (typeof record.verse === 'string') verse = record.verse;
      else if (positiveInteger(record.verse)) verse = String(record.verse);
      if (!verse || !Array.isArray(sourceNumbers) ||
          !sourceNumbers.some(n => String(n) === verse)) {
        fail(label + ' has an invalid verse label for this chapter.', 'invalid-reference');
      }
    } else {
      verse = positiveInteger(record.verse);
      const available = Array.isArray(sourceNumbers)
        ? sourceNumbers.some(n => String(n) === String(verse))
        : verse && verse <= book.verseCounts?.[chapter - 1];
      if (!verse || !available) fail(label + ' has an invalid verse for this chapter.', 'invalid-reference');
    }
    result.verse = verse;
    result.key += '/' + verse;
  }
  if (Object.prototype.hasOwnProperty.call(record, 'verseLabel') && record.verseLabel !== undefined) {
    if (!hasVerse || typeof record.verseLabel !== 'string') {
      fail(label + ' has an invalid display label.', 'invalid-reference');
    }
    const verseLabel = record.verseLabel.trim();
    if (!verseLabel || verseLabel.length > MAX_VERSE_LABEL_LENGTH ||
        /[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/.test(verseLabel)) {
      fail(label + ' has an invalid display label.', 'invalid-reference');
    }
    result.verseLabel = verseLabel;
  }
  return result;
}

/** Validate every record before returning any result; names and keys are derived. */
export function normalizeBookmarks(records, options) {
  const context = contextFor(options);
  if (!Array.isArray(records) || records.length > MAX_RECORDS) {
    fail('The bookmark list is missing or too large.', 'invalid-file');
  }
  const canonical = records.map((record, index) => canonicalBookmark(record, index, context));
  const unique = new Map();
  for (const bookmark of canonical) {
    if (!unique.has(bookmark.key)) unique.set(bookmark.key, bookmark);
  }
  return [...unique.values()];
}

/** Parse either the versioned export format or a legacy bare bookmark array. */
export function parseBookmarkFile(text, options) {
  if (typeof text !== 'string') fail('Choose a JSON bookmark file.', 'invalid-file');
  if (new TextEncoder().encode(text).byteLength > MAX_IMPORT_BYTES) {
    fail('The bookmark file is too large. Choose a JSON file no larger than 4 MiB.', 'file-too-large');
  }
  let payload;
  try {
    payload = JSON.parse(text.replace(/^\uFEFF/, ''));
  } catch {
    fail('This file is not valid JSON.', 'invalid-json');
  }
  if (Array.isArray(payload)) return normalizeBookmarks(payload, options);
  if (!isRecord(payload) || payload.format !== BOOKMARK_FILE_FORMAT ||
      payload.version !== BOOKMARK_FILE_VERSION) {
    fail('This is not a supported Bible Readers bookmark file.', 'unsupported-format');
  }
  if (payload.reader !== options?.readerId) {
    fail('This file belongs to a different reader. Import it in the matching reader.', 'wrong-reader');
  }
  return normalizeBookmarks(payload.bookmarks, options);
}

export function createBookmarkExport(bookmarks, options, exportedAt = new Date()) {
  const canonical = normalizeBookmarks(bookmarks, options);
  if (!(exportedAt instanceof Date) || !Number.isFinite(exportedAt.getTime())) {
    fail('The export date is invalid.', 'invalid-date');
  }
  return {
    format: BOOKMARK_FILE_FORMAT,
    version: BOOKMARK_FILE_VERSION,
    reader: options.readerId,
    exportedAt: exportedAt.toISOString(),
    bookmarks: canonical
  };
}

/** Existing unique bookmarks retain their order and display labels. */
export function mergeBookmarkCollections(existing, incoming, options) {
  const before = normalizeBookmarks(existing, options);
  const additions = normalizeBookmarks(incoming, options);
  const merged = new Map(before.map(bookmark => [bookmark.key, bookmark]));
  let addedCount = 0;
  for (const bookmark of additions) {
    if (merged.has(bookmark.key)) continue;
    merged.set(bookmark.key, bookmark);
    addedCount++;
  }
  return {
    bookmarks: [...merged.values()],
    addedCount,
    existingCount: before.length,
    importedCount: additions.length
  };
}

/** The UI invokes its persistence adapter only after this entire step succeeds. */
export function prepareBookmarkImport(text, existing, options) {
  return mergeBookmarkCollections(existing, parseBookmarkFile(text, options), options);
}

function countLabel(number) {
  return number + ' bookmark' + (number === 1 ? '' : 's');
}

/** Install controls only when called by a reader after its catalog has loaded. */
export function setupBookmarkTransfer({
  readerId, readerName, mount, getBookmarks, getCatalog, applyBookmarks, notify
}) {
  if (!mount?.ownerDocument || typeof getBookmarks !== 'function' ||
      typeof getCatalog !== 'function' || typeof applyBookmarks !== 'function') {
    throw new TypeError('Bookmark transfer requires a mount and reader adapters.');
  }
  contextFor({readerId, catalog: getCatalog()});
  const document = mount.ownerDocument;
  const window = document.defaultView;
  const heading = document.createElement('h3');
  heading.textContent = 'Move bookmarks';
  const actions = document.createElement('div');
  actions.className = 'bookmark-transfer-actions';
  const exportButton = document.createElement('button');
  exportButton.type = 'button';
  exportButton.textContent = 'Export bookmarks';
  const importButton = document.createElement('button');
  importButton.type = 'button';
  importButton.textContent = 'Import bookmarks';
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = 'application/json,.json';
  input.hidden = true;
  input.setAttribute('aria-label', (readerName || readerId) + ' bookmark file');
  const explanation = document.createElement('p');
  explanation.textContent = 'Save a JSON backup or merge bookmarks from this reader. Files are processed only in your browser.';
  const status = document.createElement('p');
  status.className = 'bookmark-transfer-status';
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  status.setAttribute('aria-atomic', 'true');
  status.hidden = true;
  actions.append(exportButton, importButton);
  mount.replaceChildren(heading, actions, input, explanation, status);

  const options = () => ({readerId, catalog: getCatalog()});
  function report(message, error = false) {
    status.textContent = message;
    status.dataset.kind = error ? 'error' : 'success';
    status.hidden = false;
    if (typeof notify === 'function') notify(message);
  }
  function busy(value) {
    exportButton.disabled = value;
    importButton.disabled = value;
    mount.setAttribute('aria-busy', String(value));
  }

  exportButton.addEventListener('click', () => {
    let href;
    try {
      const payload = createBookmarkExport(getBookmarks(), options());
      const blob = new window.Blob([JSON.stringify(payload, null, 2) + '\n'], {
        type: 'application/json;charset=utf-8'
      });
      href = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = href;
      link.download = 'bible-readers-' + readerId + '-bookmarks-' + payload.exportedAt.slice(0, 10) + '.json';
      link.hidden = true;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(href), 1000);
      report('Download started for ' + countLabel(payload.bookmarks.length) + '.');
    } catch (error) {
      if (href) window.URL.revokeObjectURL(href);
      report(error instanceof BookmarkTransferError ? error.message : 'The bookmark file could not be exported.', true);
    }
  });

  importButton.addEventListener('click', () => input.click());
  input.addEventListener('change', async () => {
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    let validated = false;
    busy(true);
    try {
      if (file.size > MAX_IMPORT_BYTES) {
        fail('The bookmark file is too large. Choose a JSON file no larger than 4 MiB.', 'file-too-large');
      }
      const result = prepareBookmarkImport(await file.text(), getBookmarks(), options());
      validated = true;
      const persisted = applyBookmarks(result.bookmarks);
      if (persisted === false) {
        report('Bookmarks merged for this visit only. Browser storage is unavailable.', true);
      } else if (!result.addedCount) {
        report('No new bookmarks to add. Your existing bookmarks are kept.');
      } else {
        report('Added ' + countLabel(result.addedCount) + '. Your existing bookmarks are kept.');
      }
    } catch (error) {
      const message = error instanceof BookmarkTransferError ? error.message : 'The bookmark file could not be imported.';
      report(message + (validated ? '' : ' No bookmarks were changed.'), true);
    } finally {
      busy(false);
    }
  });
  return {exportButton, importButton, input, status};
}
