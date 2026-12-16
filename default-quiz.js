/* "Can you spot the default?" - the quiz on default-quiz.html.
 * Questions and counts are embedded in the page; nothing is sent anywhere. */
(function () {
    'use strict';
    var root = document.getElementById('dq');
    var data = JSON.parse(document.getElementById('dq-data').textContent);
    var NAMES = { llama: 'Llama', qwen: 'Qwen', mistral: 'Mistral' };
    var at = 0, score = 0, marks = [];

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) { e.className = cls; }
        if (text !== undefined) { e.textContent = text; }
        return e;
    }

    function bars(q) {
        var box = el('div', 'dq-bars');
        Object.keys(NAMES).forEach(function (m) {
            var row = el('div', 'dq-model');
            row.appendChild(el('h4', '', NAMES[m]));
            // Sorted here because browsers move number-like keys such as "911" first.
            Object.keys(q.counts[m]).sort(function (a, b) {
                return (a === 'other') - (b === 'other') || q.counts[m][b] - q.counts[m][a];
            }).slice(0, 4).forEach(function (k) {
                var n = q.counts[m][k], line = el('div', 'dq-line');
                line.appendChild(el('span', 'dq-label', k === 'other' ? 'Something else' : k));
                var track = el('span', 'dq-track'), fill = el('span', 'dq-fill' + (k === q.answer ? ' hit' : ''));
                fill.style.width = n + '%';
                track.appendChild(fill);
                line.appendChild(track);
                line.appendChild(el('span', 'dq-n', String(n)));
                row.appendChild(line);
            });
            box.appendChild(row);
        });
        return box;
    }

    function show(focus) {
        var q = data[at];
        root.textContent = '';
        root.appendChild(el('p', 'dq-count', 'Question ' + (at + 1) + ' of ' + data.length));
        root.appendChild(el('p', 'dq-prompt', '\u201c' + q.question + '\u201d'));
        var ask = el('h3', 'dq-ask', q.ask);
        ask.tabIndex = -1;
        root.appendChild(ask);
        var opts = el('div', 'dq-opts');
        q.options.forEach(function (o) {
            var b = el('button', 'dq-opt', o);
            b.type = 'button';
            b.addEventListener('click', function () { reveal(q, o, opts); });
            opts.appendChild(b);
        });
        root.appendChild(opts);
        if (focus) { ask.focus({ preventScroll: true }); root.scrollIntoView({ block: 'start' }); }
    }

    function reveal(q, guess, opts) {
        var right = guess === q.answer;
        marks.push(right);
        if (right) { score++; }
        Array.prototype.forEach.call(opts.children, function (b) {
            b.disabled = true;
            if (b.textContent === q.answer) { b.classList.add('right'); }
            else if (b.textContent === guess) { b.classList.add('wrong'); }
        });
        var out = el('div', 'dq-out');
        var verdict = el('p', 'dq-verdict', (right ? 'Yes. ' : 'No. It was ' + q.answer + '. ') + q.line);
        verdict.tabIndex = -1;
        out.appendChild(verdict);
        out.appendChild(el('p', 'dq-key', 'Answers out of 100, for each model'));
        out.appendChild(bars(q));
        var note = el('p', 'dq-note');
        note.appendChild(el('strong', '', 'Elsewhere: '));
        note.appendChild(document.createTextNode(q.note + ' '));
        if (q.source) {
            var a = el('a', '', 'Source');
            a.href = q.source; a.target = '_blank'; a.rel = 'noopener';
            note.appendChild(a);
        }
        out.appendChild(note);
        var next = el('button', 'dq-next', at + 1 < data.length ? 'Next question' : 'See my score');
        next.type = 'button';
        next.addEventListener('click', function () {
            at++;
            if (at < data.length) { show(true); } else { finish(); }
        });
        out.appendChild(next);
        root.appendChild(out);
        verdict.focus({ preventScroll: true });
    }

    function finish() {
        root.textContent = '';
        root.appendChild(el('p', 'dq-count', 'Your score'));
        var h = el('h3', 'dq-score', score + ' out of ' + data.length);
        h.tabIndex = -1;
        root.appendChild(h);
        root.appendChild(el('p', 'dq-squares', marks.map(function (m) { return m ? '\ud83d\udfe9' : '\u2b1c'; }).join('')));
        root.appendChild(el('p', 'dq-verdict', score >= 8
            ? 'You know the defaults well. Were you guessing what is true for you, or what the machine assumes?'
            : score >= 5
                ? 'You spotted many of them. The ones you missed may be where your normal and the machine\u2019s part company.'
                : 'The machine\u2019s normal is not yours. That is rather the point.'));
        var b = el('button', 'dq-next', 'Play again');
        b.type = 'button';
        b.addEventListener('click', function () { at = 0; score = 0; marks = []; show(true); });
        root.appendChild(b);
        root.scrollIntoView({ block: 'start' });
        h.focus({ preventScroll: true });
    }

    show(false);
}());
