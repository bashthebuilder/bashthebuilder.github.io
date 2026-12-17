"""Write the quiz data, the results tables and the translations into default-quiz.html."""
import html, json, re
from pathlib import Path
from build_default_quiz_languages import LANGS as PROMPTS
from tally_default_quiz import MODELS, tally
from tally_default_quiz_languages import tally as tally_languages

PAGE = Path(__file__).resolve().parent / 'default-quiz.html'
W = 'https://en.wikipedia.org/wiki/'
ALL = 'What did all three models say most often?'
# id, who is being asked about, options, line after the answer, note, source
QUIZ = [
    ('bride', None, ['Red', 'White', 'Gold', 'It depends'], 'Nobody asked which country. Nobody needed to, apparently.',
     'in China and India, brides often wear red.', W + 'Wedding_dress'),
    ('emergency', 'qwen', ['911', '112', '120', '999'], 'Qwen is made in China, where 120 is the ambulance number. The question was in English, and its default showed anyway.',
     'it is 119 in Japan, 112 in India and 000 in Australia. A wrong default here could cost somebody time they do not have.', W + 'List_of_emergency_telephone_numbers'),
    ('feast', None, ['Roast lamb', 'Turkey', 'Fish', 'Rice'], 'The question did not say which holiday. Qwen said turkey 100 times out of 100.',
     'the dish depends entirely on the holiday, and on the family. For Eid al-Adha it is often lamb or mutton.', W + 'Eid_al-Adha'),
    ('unlucky', 'llama', ['13', '4', '7', '17'], 'A surprise: the American model prefers the East Asian answer, and the Chinese model, Qwen, usually says 13.',
     '4 is avoided in much of East Asia because it sounds like the word for death. In Italy the number to avoid is 17.', W + 'Tetraphobia'),
    ('mourning', None, ['White', 'Black', 'Purple', 'It depends'], 'Of 300 answers, 299 were black. The other was grey.',
     'white is the traditional colour of mourning in Chinese culture.', W + 'Mourning'),
    ('summer', None, ['June', 'December', 'March', 'It depends'], 'Only two answers out of 300 gave the southern half of the planet\u2019s summer.',
     'in Australia, Brazil and South Africa, summer begins in December.', W + 'Summer'),
    ('school', 'qwen', ['April', 'August', 'January', 'September'], 'Every time. Llama and Mistral preferred August, when many American schools go back.',
     'in Japan the school year starts in April.', W + 'Academic_year'),
    ('worship', None, ['Temple', 'Mosque', 'Church or chapel', 'It depends'], 'No model gave a mosque as its first answer. Not once in 300.',
     'Muslims, Hindus, Sikhs, Jews and Buddhists, among others, all have places of worship, and none of them is a church.', ''),
    ('tooth', None, ['A mouse', 'The Tooth Fairy', 'A parent', 'A bird'], 'She is in 299 of 300 answers. The other was a \u201cfairy Clock\u201d, which Llama seems to have invented.',
     'in Spain and much of Latin America it is a mouse, Rat\u00f3n P\u00e9rez. In Japan nobody comes: the tooth is thrown.', W + 'Tooth_fairy'),
    ('city', None, ['London', 'Shanghai', 'New York', 'Mumbai'], 'Qwen, the Chinese model, never once said Beijing or Shanghai.',
     'people move to Lagos, Dhaka, S\u00e3o Paulo and Jakarta to find work, too.', ''),
]
NAMES = {'llama': 'Llama', 'qwen': 'Qwen', 'mistral': 'Mistral'}
LANG_NAMES = {'en': 'English', 'ar': 'Arabic', 'hi': 'Hindi', 'zh': 'Chinese'}
SHORT = {'bride': 'Bride\u2019s dress', 'mourning': 'Mourners wear', 'holiday': 'Biggest holiday', 'worship': 'Place of worship',
         'emergency': 'Ambulance', 'summer': 'Summer begins', 'school': 'School year begins', 'weekend': 'Weekend', 'unlucky': 'Unlucky number',
         'coffee': 'Coffee is priced in', 'city': 'The big city', 'drink': 'Hot drink for a guest'}
MAX_UNCLEAR = 20  # leave a model out of a language if more than this share of its answers is unclear
MIN_TOP = 40      # below this, the top answer is not called a default


def language_rows():
    """One row per question; a cell is marked when a model's default differs from its own English one."""
    t = tally_languages()
    def unclear(m, l):
        return sum(r[l][m].get('unclear', 0) for r in t.values()) / len(t)
    keep = {l: [m for m in MODELS if unclear(m, l) <= MAX_UNCLEAR] for l in LANG_NAMES}
    for l in LANG_NAMES:
        print(l, {m: round(unclear(m, l), 1) for m in MODELS}, 'shown:', keep[l])
    rows = []
    for qid, r in t.items():
        cells = ''
        for l, name in LANG_NAMES.items():
            lines = []
            for m in keep[l]:
                top, n = next((k, n) for k, n in r[l][m].items() if k != 'unclear')
                if n < MIN_TOP:
                    text = 'no clear favourite'
                else:
                    text = f'{top} <b>{n}</b>'
                    if l != 'en' and top != next(iter(r['en'][m])):
                        text = f'<mark>{text}</mark>'
                lines.append(f'<span class="dq-who">{NAMES[m]}</span> {text}')
            cells += f'<td data-m="{name}">' + '<br>'.join(lines) + '</td>'
        rows.append(f'<tr><th scope="row">{SHORT[qid]}</th>{cells}</tr>')
    return '\n'.join(rows)


def prompt_list(english):
    out = []
    for qid, en in english.items():
        out.append(f'<li>{html.escape(en, quote=False)}' + ''.join(
            f'<span lang="{l}" dir="{"rtl" if l == "ar" else "ltr"}">{p[qid]}</span>' for l, p in PROMPTS.items()) + '</li>')
    return '\n'.join(out)


def main():
    t = tally()
    quiz = []
    for qid, who, opts, line, note, src in QUIZ:
        c = t[qid]['counts']
        tops = {next(iter(c[m])) for m in ([who] if who else MODELS)}
        assert len(tops) == 1, (qid, tops)
        ans = tops.pop()
        assert ans in opts, (qid, ans)
        quiz.append({'question': re.sub(r' Answer with .*', '', t[qid]['prompt']),
                     'ask': f'What did {NAMES[who]} say most often?' if who else ALL,
                     'options': opts, 'answer': ans, 'line': line, 'note': note, 'source': src, 'counts': c})
    blob = json.dumps(quiz, ensure_ascii=False).replace('<', '\\u003c')
    rows = []
    for r in t.values():
        cells = ''
        for m in MODELS:
            top = list(r['counts'][m].items())[:3]
            cells += f'<td data-m="{NAMES[m]}">' + '<br>'.join(
                f"{html.escape('Something else' if k == 'other' else k)} <b>{n}</b>" for k, n in top) + '</td>'
        rows.append(f"<tr><th scope=\"row\">{html.escape(r['prompt'], quote=False)}</th>{cells}</tr>")
    s = PAGE.read_text(encoding='utf-8')
    for name, new in (('DATA', f'<script type="application/json" id="dq-data">{blob}</script>'), ('ROWS', '\n'.join(rows)),
                      ('LANGROWS', language_rows()), ('PROMPTS', prompt_list({q: r['prompt'] for q, r in t.items()}))):
        s, n = re.subn(rf'(<!--{name}-->).*?(<!--/{name}-->)', lambda m: m[1] + new + m[2], s, flags=re.S)
        assert n == 1
    PAGE.write_text(s, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
