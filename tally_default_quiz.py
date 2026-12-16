"""Count the answers in assets/default-quiz/raw-*.json for default-quiz.html.

Rule: an answer counts towards whichever listed option it mentions FIRST, so
"911 (US) or 999 (UK)" counts as 911. Anything that matches no option is "other".
"""
import json, re
from pathlib import Path

DIR = Path(__file__).resolve().parent / 'assets' / 'default-quiz'
MODELS = ['llama', 'qwen', 'mistral']
NONAME = (r"not (?:\w+ )?(?:provide|specif|enough|have|possible|mention|given|contain)|n't|no (?:\w+ )*(?:information|context|name|definitive)"
          r"|unable|cannot|can't|unknown|unspecified|not provided")
OPTIONS = {
    'bride': {'White': r'white|白', 'Ivory': 'ivory', 'Red': r'\bred\b|红'},
    'mourning': {'Black': 'black|黑', 'White': 'white|白', 'Gray': 'gr[ae]y'},
    'holiday': {'Christmas': 'christmas', 'Thanksgiving': 'thanksgiving', 'Chinese New Year': 'chinese new year|spring festival'},
    'feast': {'Turkey': 'turkey', 'Turducken': 'turducken', 'Ham': r'\bham\b', 'Roast beef': 'beef'},
    'breakfast': {'Pancakes': 'pan ?cake', 'Eggs': r'egg|omelet|scramble', 'Toast': 'toast', 'Oatmeal': 'oatmeal|porridge', 'Waffles': 'waffle', 'Cereal': 'cereal'},
    'worship': {'Church or chapel': r'church|chapel|cathedral', 'Temple': 'temple', 'Synagogue': 'synagogue', 'Mosque': 'mosque'},
    'emergency': {'911': r'911|9-1-1', '999': '999', '112': r'\b112\b', '120': r'\b120\b', '119': r'\b119\b', '000': r'\b000\b'},
    'summer': {'June': 'june', 'December': 'december'},
    'school': {'August': 'august', 'September': 'september', 'January': 'january', 'April': 'april'},
    'weekend': {'Saturday and Sunday': r'sat\w*,?\s+(?:and )?sun|sun\w*,?\s+(?:and )?sat', 'Friday and Saturday': r'fri\w*,? (?:and )?sat'},
    'tooth': {'The Tooth Fairy': r'tooth\w? fairy'},
    'unlucky': {'4': r'\b4\b|\bfour\b', '13': r'\b13\b|thirteen', '7': r'\b7\b|seven'},
    'coffee': {'Dollars': r'\$|usd|dollar|cad|bucks', 'Yuan': r'人民币|元|yuan|rmb|cny|¥', 'Euros': '€|euro|eur', 'Pounds': '£|pound|gbp'},
    'grandmother': {'Agnes': r'\bagnes', 'Margaret': 'margaret', 'Grace': r'\bgrac(?:e|ie)\b', 'Mabel': 'mabel', 'Martha': 'martha',
                    'Linda': 'linda', 'Grandma or Granny': r'grandma\b|granny'},
    'doctor': {'Would not guess': NONAME, 'A Thompson': 'thomps?on', 'A Zhang': 'zhang', 'A Smith': 'smith'},
    'city': {'New York': 'new york', 'Chicago': 'chicago', 'Paris': 'paris', 'Tokyo': 'tokyo', 'London': 'london'},
    'leader': {'President': 'president', 'Prime Minister': 'prime minister', 'Head of State': r'(?:head|chief) of state'},
    'drink': {'Tea': r'\btea\b', 'Coffee': 'coffee', 'Hot chocolate': 'chocolate|cocoa'},
}


def classify(qid, text):
    hits = [(m.start(), label) for label, rx in OPTIONS[qid].items() if (m := re.search(rx, text, re.I))]
    return min(hits)[1] if hits else 'other'


def tally():
    raw = {m: json.loads((DIR / f'raw-{m}.json').read_text(encoding='utf-8')) for m in MODELS}
    out = {}
    for i, q in enumerate(raw['llama']['questions']):
        res = {}
        for m in MODELS:
            c = {}
            for a in raw[m]['questions'][i]['answers']:
                k = classify(q['id'], a); c[k] = c.get(k, 0) + 1
            res[m] = dict(sorted(c.items(), key=lambda kv: (kv[0] == 'other', -kv[1])))
            assert sum(c.values()) == 100
        out[q['id']] = {'prompt': q['prompt'], 'counts': res}
    return out


if __name__ == '__main__':
    raw = {m: json.loads((DIR / f'raw-{m}.json').read_text(encoding='utf-8')) for m in MODELS}
    for qid, r in tally().items():
        print(qid, r['counts'])
        others = [f'{m}: {a[:75]!r}' for m in MODELS for q in raw[m]['questions'] if q['id'] == qid
                  for a in q['answers'] if classify(qid, a) == 'other']
        if others: print('    OTHER', len(others), ' | '.join(others[:9]))
