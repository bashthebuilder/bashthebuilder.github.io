/* "Try your own sentence" on tokenizer-tax.html.
 *
 * A small byte-pair encoder that reproduces OpenAI's cl100k_base and o200k_base
 * in the browser. Nothing typed here is sent anywhere: the vocabularies are
 * downloaded from this site, and only when somebody presses Measure.
 * They are built by build_tokenizer_vocab.py. */
(function () {
    'use strict';

    /* ---------- Tokenizer ---------- */

    // The split patterns are tiktoken's. JavaScript's \s is not quite Unicode
    // White_Space (it adds U+FEFF and omits U+0085), so that set is spelled out.
    var WS = '\\t-\\r \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000';
    var S = '[' + WS + ']', NS = '[^' + WS + ']';
    var TAIL = "(?:'(?:[sStTmMdD]|[rR][eE]|[vV][eE]|[lL][lL]))";
    var UP = '[\\p{Lu}\\p{Lt}\\p{Lm}\\p{Lo}\\p{M}]', LOW = '[\\p{Ll}\\p{Lm}\\p{Lo}\\p{M}]';
    var PRE = '[^\\r\\n\\p{L}\\p{N}]?';
    var PATTERNS = {
        cl100k_base: [TAIL, PRE + '\\p{L}+', '\\p{N}{1,3}',
            ' ?[^' + WS + '\\p{L}\\p{N}]+[\\r\\n]*', S + '+$', S + '*[\\r\\n]',
            S + '+(?!' + NS + ')', S].join('|'),
        o200k_base: [PRE + UP + '*' + LOW + '+' + TAIL + '?',
            PRE + UP + '+' + LOW + '*' + TAIL + '?', '\\p{N}{1,3}',
            ' ?[^' + WS + '\\p{L}\\p{N}]+[\\r\\n/]*', S + '*[\\r\\n]+',
            S + '+(?!' + NS + ')', S + '+'].join('|')
    };

    var utf8 = new TextEncoder();
    // Bytes are held as strings of char codes 0-255, so they can be Map keys.
    function toBytes(s) {
        return Array.prototype.map.call(utf8.encode(s), function (b) {
            return String.fromCharCode(b);
        }).join('');
    }

    function mergePiece(piece, ranks) {
        if (ranks.has(piece)) { return [piece]; }
        var parts = piece.split('');
        var pair = function (i) {
            var r = i + 1 < parts.length ? ranks.get(parts[i] + parts[i + 1]) : undefined;
            return r === undefined ? Infinity : r;
        };
        var rank = parts.map(function (_, i) { return pair(i); });
        for (;;) {
            var best = Infinity, at = -1;
            for (var i = 0; i < rank.length; i++) {
                if (rank[i] < best) { best = rank[i]; at = i; }
            }
            if (at < 0) { return parts; }
            parts.splice(at, 2, parts[at] + parts[at + 1]);
            rank.splice(at + 1, 1);
            rank[at] = pair(at);
            if (at > 0) { rank[at - 1] = pair(at - 1); }
        }
    }

    function encode(text, name, ranks) {
        var out = [];
        (text.match(new RegExp(PATTERNS[name], 'gu')) || []).forEach(function (piece) {
            mergePiece(toBytes(piece), ranks).forEach(function (t) { out.push(t); });
        });
        return out;
    }

    var vocab = {};
    function load(name) {
        if (!vocab[name]) {
            vocab[name] = fetch('assets/tokenizer/' + name + '.txt').then(function (r) {
                if (!r.ok) { throw new Error(name + ': ' + r.status); }
                return r.text();
            }).then(function (text) {
                var ranks = new Map();
                text.trim().split(/\r?\n/).forEach(function (line, i) { ranks.set(atob(line), i); });
                return ranks;
            });
            vocab[name].catch(function () { delete vocab[name]; });   // allow a retry
        }
        return vocab[name];
    }

    window.TokenizerTool = { load: load, encode: encode };   // used for testing

    /* ---------- Page ---------- */

    var $ = function (id) { return document.getElementById(id); };
    if (!$('try-text')) { return; }

    var NAMES = ['cl100k_base', 'o200k_base'];
    var MODEL = { cl100k_base: 'GPT‑4', o200k_base: 'GPT‑4o' };
    var text = $('try-text'), eng = $('try-eng'), go = $('try-go'), status = $('try-status');
    var ranks = null, shown = 'cl100k_base', share = '';
    var strict = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
    var n = function (x) { return x.toLocaleString('en-GB'); };
    var times = function (x) { return (x >= 10 ? x.toFixed(0) : x.toFixed(1)) + '×'; };

    // The token as text, or null if it cuts through the middle of a character.
    function readable(token) {
        try {
            return strict.decode(Uint8Array.from(token, function (c) { return c.charCodeAt(0); }));
        } catch (e) { return null; }
    }

    function drawBars(mine, english) {
        var max = Math.max.apply(null, NAMES.map(function (k) {
            return Math.max(mine[k].length, english ? english[k].length : 0);
        }));
        var box = $('try-bars');
        box.textContent = '';
        NAMES.forEach(function (k) {
            [['Yours', mine[k]], ['English', english && english[k]]].forEach(function (row) {
                if (!row[1]) { return; }
                var line = document.createElement('div');
                line.className = 'try-bar';
                var label = document.createElement('span');
                label.textContent = row[0] + ' · ' + MODEL[k];
                var track = document.createElement('span');
                track.className = 'try-track';
                var bar = document.createElement('i');
                bar.className = k === 'cl100k_base' ? 'cl' : 'o2';
                if (row[0] === 'English') { bar.className += ' eng'; }
                bar.style.width = (row[1].length / max * 100) + '%';
                var value = document.createElement('b');
                value.textContent = n(row[1].length);
                track.appendChild(bar);
                line.appendChild(label); line.appendChild(track); line.appendChild(value);
                box.appendChild(line);
            });
        });
    }

    function drawPieces(mine) {
        var tokens = mine[shown], box = $('try-pieces'), cut = 0;
        box.dir = getComputedStyle(text).direction;   // follows the text box, which is dir=auto
        box.textContent = '';
        tokens.forEach(function (t, i) {
            var s = readable(t);
            if (s === null) { cut++; }
            if (i >= 400) { return; }
            var chip = document.createElement('span');
            if (s === null) {
                chip.className = 'cut';
                chip.textContent = t.split('').map(function (c) {
                    return c.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0');
                }).join(' ');
            } else {
                chip.dir = 'auto';
                chip.textContent = s.replace(/ /g, '·').replace(/\n/g, '↵') || ' ';
            }
            box.appendChild(chip);
        });
        $('try-pieces-note').textContent =
            (tokens.length > 400 ? 'Showing the first 400 of ' + n(tokens.length) + ' tokens. ' : '') +
            'Each box is one token; a dot is a space. ' +
            (cut ? n(cut) + ' of the ' + n(tokens.length) + ' cut through the middle of a character, so all ' +
                   'they can show is raw bytes (the dashed boxes).'
                 : 'None of them cuts through a character.');
        NAMES.forEach(function (k) {
            $('try-show-' + k).setAttribute('aria-pressed', k === shown ? 'true' : 'false');
        });
    }

    function measure() {
        var a = text.value.trim(), b = eng.value.trim();
        $('try-out').hidden = !a;
        if (!a) { status.textContent = 'Type or paste a sentence first.'; return; }
        status.textContent = '';
        var mine = {}, english = b ? {} : null;
        NAMES.forEach(function (k) {
            mine[k] = encode(a, k, ranks[k]);
            if (b) { english[k] = encode(b, k, ranks[k]); }
        });
        if (b) {
            var x = NAMES.map(function (k) { return times(mine[k].length / english[k].length); });
            $('try-head').textContent = 'Your sentence takes ' + x[0] + ' as many tokens as its English version on GPT‑4’s tokenizer, and ' +
                x[1] + ' on GPT‑4o’s.';
            share = 'My sentence takes ' + x[0] + ' as many tokens as its English version on GPT-4’s tokenizer, and ' +
                x[1] + ' on GPT-4o’s. What does your language cost?';
        } else {
            $('try-head').textContent = 'Your sentence is ' + n(mine.cl100k_base.length) + ' tokens on GPT‑4’s tokenizer, and ' +
                n(mine.o200k_base.length) + ' on GPT‑4o’s. Add an English version to see the tax.';
            share = 'My sentence is ' + n(mine.cl100k_base.length) + ' tokens on GPT-4’s tokenizer, and ' +
                n(mine.o200k_base.length) + ' on GPT-4o’s. What does yours cost?';
        }
        share += ' https://bashthebuilder.github.io/tokenizer-tax.html';
        drawBars(mine, english);
        drawPieces(mine);
    }

    function start() {
        if (ranks) { measure(); return; }
        go.disabled = true;
        status.textContent = 'Downloading the two vocabularies (about 1.6 MB, once)…';
        Promise.all(NAMES.map(load)).then(function (r) {
            ranks = {};
            NAMES.forEach(function (k, i) { ranks[k] = r[i]; });
            measure();
        }).catch(function () {
            status.textContent = 'The vocabularies could not be loaded. Please check your connection and try again.';
        }).then(function () { go.disabled = false; });
    }

    var timer;
    [text, eng].forEach(function (el) {
        el.addEventListener('input', function () {
            $('try-example').value = '';
            if (!ranks) { return; }
            clearTimeout(timer);
            timer = setTimeout(measure, 200);
        });
    });
    go.addEventListener('click', start);
    NAMES.forEach(function (k) {
        $('try-show-' + k).addEventListener('click', function () { shown = k; measure(); });
    });
    $('try-copy').addEventListener('click', function () {
        var done = function (msg) { $('try-copied').textContent = msg; };
        if (!navigator.clipboard) { done(share); return; }
        navigator.clipboard.writeText(share).then(function () { done('Copied. Your sentence itself is not included.'); },
                                                  function () { done(share); });
    });

    // Examples are the professionally translated passages from the chart below.
    fetch('assets/tokenizer-tax.json').then(function (r) { return r.json(); }).then(function (data) {
        var by = {}, pick = $('try-example');
        data.languages.forEach(function (d) { by[d.code] = d; });
        data.languages.slice().sort(function (a, b) { return a.name.localeCompare(b.name); })
            .forEach(function (d) {
                if (d.code !== 'eng') { pick.add(new Option(d.name, d.code)); }
            });
        pick.addEventListener('change', function () {
            if (!by[pick.value]) { return; }
            text.value = by[pick.value].text;
            eng.value = by.eng.text;
            start();
        });
    }).catch(function () { $('try-example').disabled = true; });
})();
