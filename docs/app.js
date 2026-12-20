/* app.js - wiring the list to the plan. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };

  var sample = [
    'photo-2026-11.jpg',
    'photo-2026-11.jpg',
    'cv-final.pdf',
    'lesson-recording.mp4',
    'podcast-ep12.mp3',
    'ubuntu-24.04.iso',
    'shakra-site.zip',
    'notes.txt',
    'bigfiles.py',
    'invoice-december.pdf',
    'IMG_2043.HEIC',
    'screenshot 2026-12-01.png',
    'receipt',
    '.env'
  ].join('\n');

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function render() {
    var parsed = Tidy.parseNames($('input').value);
    var moves = Tidy.plan(parsed.names);
    var counts = Tidy.summarise(moves);

    var summary = $('summary');
    var folders = $('folders');
    var rows = $('rows');
    var status = $('status');

    if (!moves.length) {
      summary.textContent = 'Nothing planned yet.';
      folders.innerHTML = '';
      rows.innerHTML = '<p class="empty">Paste the file names on the left, or press "Try it with a sample".</p>';
      status.textContent = parsed.skipped ? parsed.skipped + ' line(s) looked like a path and were skipped.' : '';
      return;
    }

    summary.textContent = moves.length + ' file(s), sorted into ' + Object.keys(counts).length + ' folder(s).';
    folders.innerHTML = Object.keys(counts).sort().map(function (name) {
      return '<span class="chip">' + esc(name) + ' <b>' + counts[name] + '</b></span>';
    }).join('');

    rows.innerHTML = moves.map(function (move) {
      return '' +
        '<div class="row' + (move.hidden ? ' hidden-file' : '') + '">' +
          '<span class="name" title="' + esc(move.name) + '">' + esc(move.name) + '</span>' +
          '<span class="arrow">→</span>' +
          '<span class="target">' + esc(move.target) + '</span>' +
        '</div>';
    }).join('');

    var parts = [];
    if (parsed.skipped) parts.push(parsed.skipped + ' line(s) looked like a path and were skipped');
    if (moves.some(function (m) { return m.hidden; })) parts.push('names starting with a dot are shown, but the tool leaves hidden files alone');
    status.textContent = parts.join(' · ');
  }

  $('input').addEventListener('input', render);

  $('sample').addEventListener('click', function () {
    $('input').value = sample;
    render();
    $('input').focus();
  });

  $('clear').addEventListener('click', function () {
    $('input').value = '';
    render();
    $('input').focus();
  });

  render();
})();
