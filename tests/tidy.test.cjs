/* node tests/tidy.test.cjs */
const assert = require('node:assert/strict');
const T = require('../docs/tidy.js');

let passed = 0;
function test(name, fn) { fn(); passed++; console.log('ok  ' + name); }

test('files land in the right folder', () => {
  assert.equal(T.categoryFor('photo.jpg'), 'Images');
  assert.equal(T.categoryFor('cv.pdf'), 'Documents');
  assert.equal(T.categoryFor('clip.mp4'), 'Video');
  assert.equal(T.categoryFor('song.mp3'), 'Audio');
  assert.equal(T.categoryFor('pack.zip'), 'Archives');
  assert.equal(T.categoryFor('app.py'), 'Code');
});

test('capital letters and unknown types are handled', () => {
  assert.equal(T.categoryFor('PHOTO.JPEG'), 'Images');
  assert.equal(T.categoryFor('notes'), 'Other');
  assert.equal(T.categoryFor('thing.xyz'), 'Other');
  assert.equal(T.categoryFor('backup.tar.gz'), 'Archives');
});

test('the extension is read from the last dot only', () => {
  assert.equal(T.extensionOf('my.photo.final.png'), 'png');
  assert.equal(T.extensionOf('no-extension'), '');
});

test('a pasted list is split one name per line', () => {
  const parsed = T.parseNames('photo.jpg\n  cv.pdf  \n\nclip.mp4\n');
  assert.deepEqual(parsed.names, ['photo.jpg', 'cv.pdf', 'clip.mp4']);
  assert.equal(parsed.skipped, 0);
});

test('windows line endings do not end up in a name', () => {
  const parsed = T.parseNames('photo.jpg\r\ncv.pdf\r\n');
  assert.deepEqual(parsed.names, ['photo.jpg', 'cv.pdf']);
});

test('a full path is counted and skipped, not guessed at', () => {
  const parsed = T.parseNames('photo.jpg\n/home/you/Downloads/cv.pdf\n');
  assert.deepEqual(parsed.names, ['photo.jpg']);
  assert.equal(parsed.skipped, 1);
});

test('the plan names the folder for each file', () => {
  const moves = T.plan(['photo.jpg', 'cv.pdf', 'notes']);
  assert.deepEqual(moves.map(m => m.target), ['Images/photo.jpg', 'Documents/cv.pdf', 'Other/notes']);
});

test('two files with the same name do not collide', () => {
  const moves = T.plan(['photo.jpg', 'photo.jpg', 'photo.jpg']);
  assert.deepEqual(moves.map(m => m.target), ['Images/photo.jpg', 'Images/photo-2.jpg', 'Images/photo-3.jpg']);
});

test('a file with no extension still gets a safe second name', () => {
  const moves = T.plan(['notes', 'notes']);
  assert.deepEqual(moves.map(m => m.target), ['Other/notes', 'Other/notes-2']);
});

test('hidden files are marked but still planned', () => {
  const moves = T.plan(['.env', 'photo.jpg']);
  assert.equal(moves[0].hidden, true);
  assert.equal(moves[1].hidden, false);
});

test('counts are grouped by folder', () => {
  const counts = T.summarise(T.plan(['a.jpg', 'b.png', 'c.pdf']));
  assert.deepEqual(counts, { Images: 2, Documents: 1 });
});

test('the plain text plan reads as a list of moves', () => {
  const text = T.planText(T.plan(['a.jpg']));
  assert.equal(text, 'a.jpg  ->  Images/a.jpg');
  assert.equal(T.planText([]), 'Nothing to sort yet.');
});

test('an empty list plans nothing', () => {
  assert.deepEqual(T.plan([]), []);
  assert.deepEqual(T.summarise([]), {});
});

console.log('\n' + passed + ' tests passed');
