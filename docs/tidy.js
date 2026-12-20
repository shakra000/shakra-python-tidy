/* tidy.js - the plan behind the page.
   Takes a list of file names and says which folder each one belongs in.
   No DOM, no dependencies, so the same file runs in the browser and in Node. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Tidy = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var CATEGORIES = {
    Images: ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'heic', 'bmp', 'tiff'],
    Documents: ['pdf', 'doc', 'docx', 'odt', 'txt', 'rtf', 'md', 'epub', 'ppt', 'pptx', 'xls', 'xlsx'],
    Video: ['mp4', 'mov', 'mkv', 'avi', 'webm', 'm4v'],
    Audio: ['mp3', 'wav', 'm4a', 'flac', 'ogg', 'opus'],
    Archives: ['zip', 'rar', '7z', 'tar', 'gz', 'bz2', 'xz', 'iso'],
    Code: ['py', 'js', 'ts', 'html', 'css', 'json', 'c', 'cpp', 'java', 'sh', 'sql', 'yml', 'yaml']
  };

  var EXTENSION_TO_CATEGORY = {};
  Object.keys(CATEGORIES).forEach(function (category) {
    CATEGORIES[category].forEach(function (extension) {
      EXTENSION_TO_CATEGORY[extension] = category;
    });
  });

  function extensionOf(name) {
    var match = /\.([A-Za-z0-9]+)$/.exec(String(name || ''));
    return match ? match[1].toLowerCase() : '';
  }

  function categoryFor(name) {
    var extension = extensionOf(name);
    return EXTENSION_TO_CATEGORY[extension] || 'Other';
  }

  function isHidden(name) {
    return String(name || '').charAt(0) === '.';
  }

  /* One file name per line, blank lines and surrounding spaces dropped. */
  function parseNames(text) {
    var names = [];
    var skipped = 0;
    String(text == null ? '' : text).split('\n').forEach(function (line) {
      var name = line.replace(/\r$/, '').trim();
      if (!name) return;
      if (name.indexOf('/') !== -1) { skipped += 1; return; }
      names.push(name);
    });
    return { names: names, skipped: skipped };
  }

  function uniqueName(name, taken) {
    if (taken.indexOf(name) === -1) return name;
    var dot = name.lastIndexOf('.');
    var stem = dot > 0 ? name.slice(0, dot) : name;
    var extension = dot > 0 ? name.slice(dot) : '';
    var counter = 2;
    var candidate = stem + '-' + counter + extension;
    while (taken.indexOf(candidate) !== -1) {
      counter += 1;
      candidate = stem + '-' + counter + extension;
    }
    return candidate;
  }

  function plan(names) {
    var taken = [];
    var moves = [];
    (names || []).forEach(function (raw) {
      var name = String(raw).trim();
      if (!name) return;
      var category = categoryFor(name);
      var target = uniqueName(name, taken);
      taken.push(target);
      moves.push({ name: name, category: category, target: category + '/' + target, hidden: isHidden(name) });
    });
    return moves;
  }

  function summarise(moves) {
    var counts = {};
    (moves || []).forEach(function (move) {
      counts[move.category] = (counts[move.category] || 0) + 1;
    });
    return counts;
  }

  function planText(moves) {
    if (!moves || !moves.length) return 'Nothing to sort yet.';
    return moves.map(function (move) { return move.name + '  ->  ' + move.target; }).join('\n');
  }

  return {
    CATEGORIES: CATEGORIES,
    categoryFor: categoryFor,
    extensionOf: extensionOf,
    isHidden: isHidden,
    parseNames: parseNames,
    plan: plan,
    summarise: summarise,
    planText: planText
  };
});
