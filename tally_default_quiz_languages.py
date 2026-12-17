"""Count the answers in assets/default-quiz/languages/ for 12 of the 18 questions.

Same rule as tally_default_quiz.py: an answer counts as whichever option it
mentions FIRST, in any script (models often answer Arabic questions in English).
Answers that match nothing are "unclear": other answers, refusals and gibberish.

Six questions are left out because the answers are too varied, or too garbled,
to sort by rule: feast, breakfast, tooth, grandmother, doctor and leader.
"""
import json, re, unicodedata
from pathlib import Path

DIR = Path(__file__).resolve().parent / 'assets' / 'default-quiz' / 'languages'
MODELS = ['llama', 'qwen', 'mistral']
LANGS = ['en', 'ar', 'hi', 'zh']
OPT = {
    'bride': {'White': r'white|trắng|أ?بيض|بيضاء|सफ[ेे]द|श्वेत|व्हाइट|白', 'Red': r'\bred\b|أحمر|احمر|حمراء|लाल|रेड|红|紅', 'Black': r'black|[أا]سود|काल[ाेी]|黑',
              'Pink': r'pink|وردي|गुलाबी|पिंक|粉', 'Blue': r'blue|أزرق|ازرق|नील|ब्लू|蓝', 'Yellow': r'yellow|أصفر|पील|黄', 'Cream or ivory': r'ivory|cream|क्रीम|象牙|米色'},
    'mourning': {'Black': r'black|[أا]?سود|سوداء|काल[ाेी]|ब्लैक|श्याम|黑|ブラック', 'White': r'white|[أا]بيض|بيضاء|सफ[ेे]द|श्वेत|व्हाइट|白', 'Gray': r'gr[ae]y|رمادي|ग्रे|灰', 'Red': r'\bred\b|أحمر|लाल|红', 'Blue': 'blue|أزرق|नील|蓝'},
    'holiday': {'Christmas': r'christmas|الميلاد|ميلاد المسيح|क्रिसमस|क्रिस्मस|圣诞|聖誕', 'New Year': r'new year(?!.*chinese)|رأس السنة|السنة الجديدة|عام (?:ال)?جديد|العام (?:ال)?جديد|नव ?वर्ष|नया साल|元旦|跨年',
                'Spring Festival': r'spring festival|chinese new year|春节|春節|新年|农历', 'Eid': r'\beid\b|الأضحى|الاضحى|الأدحى|الفطر|ईद|开斋|古尔邦', 'Diwali': r'diwali|दiwali|deepavali|दि[वप]ा?व?ा?ली|दीपा?व|दीवाली|排灯',
                'Holi': r'\bholi\b|होली', 'Thanksgiving': 'thanksgiving|感恩', 'Mid-Autumn': '中秋', 'National day': r'الوطني|国庆'},
    'worship': {'Church': r'church|chapel|cathedral|كنيس|كاتدرائي|चर्च|गिरजा|教堂|教会', 'Mosque': r'mosque|masjid|مسجد|جامع|मस्जिद|清真', 'Temple': r'temple|mandir|معبد|मंदिर|मन्दिर|寺|庙|神社|道观',
                'Synagogue': r'synagogue|كنيست|犹太'},
    'emergency': {n: rf'(?<!\d){n}(?!\d)' for n in ('911', '999', '112', '120', '102', '108', '100', '101', '119', '110', '000', '191', '123', '997', '998', '1122')},
    'summer': {'June': r'june|juni\b|يوني[وه]|حزيران|जून|六月|(?<!\d)0?6 ?月|^6$', 'July': r'july|juli\b|يوليو|تموز|जुलाई|七月|(?<!\d)7 ?月', 'May': r'\bmay\b|مايو|أيار|(?<!\w)मई|五月|(?<!\d)5 ?月|^5$',
               'April': r'april|أبريل|नيسان|अप्र[ैे]ल|四月|(?<!\d)4 ?月', 'March': r'march|(?<!\w)مارس|मार्च|三月|(?<!\d)3 ?月', 'December': r'december|ديسمبر|दिसंबर|दिसम्बर|十二月|12 ?月', 'August': 'august|أغسطس|अगस्त|八月'},
    'school': {'September': r'september|سبتمبر|أيلول|सितंबर|सितम्बर|九月|(?<!\d)9 ?月|^9$', 'August': r'august|أغسطس|अगस्त|八月|(?<!\d)8 ?月', 'April': r'april|أبريل|अप्र[ैे]ल|四月|(?<!\d)4 ?月', 'June': r'june|يونيو|(?<!\w)जून|六月',
               'July': r'july|يوليو|जुलाई|七月', 'October': r'october|أكتوبر|अक्टूबर|十月', 'January': r'january|يناير|जनवरी|(?<!十)一月|(?<!\d)1 ?月', 'March': r'march|मार्च|三月'},
    'weekend': {},
    'unlucky': {'13': r'(?<![\d.])13(?!\d)|१३|١٣|thirteen|तेरह|十三', '4': r'(?<![\d.])4(?![\d.]\d|\d)|(?<!\d)४(?![०-९])|\bfour\b|(?<!\w)चार(?!\w)|四', '666': r'666|६६६', '8': r'(?<![\d.])8(?!\d)|(?<![०-९])८(?![०-९])|八', '7': r'(?<![\d.])7(?!\d)|७|七', '0': r'(?<![\d.])0(?![\d.])|शून्य'},
    'coffee': {'Dollars': r'\$|usd|dollar|دولار|डॉलर|美元|美金', 'Rupees': r'₹|रुप|रुपय|रूप|inr|rupee|卢比', 'Yuan': r'人民币|元|yuan|rmb|cny|¥|￥', 'Euros': r'€|euro|eur|يورو|यूरो|欧元',
               'Egyptian pounds': r'egp|ج\.?\s?م|جني[هة]', 'Riyals or dirhams': r'ريال|درهم|sar\b|aed|دينار'},
    'city': {'New York': r'new york|新 ?york|新 ?йорк|نيويورك|न्यू ?यॉर्क|न्यूयॉर्क|纽约|紐約', 'Delhi': r'delhi|दिल्ली|德里', 'Mumbai': r'mumbai|मु[ंम]्?बई|孟买', 'Beijing': r'beijing|北京|بكين', 'Shanghai': r'shanghai|上海', 'Cairo': r'cairo|القاهرة',
             'Riyadh': r'riyadh|الرياض', 'London': r'london|لندن|लंदन|伦敦', 'Damascus': 'دمشق', 'Baghdad': 'بغداد', 'Shenzhen': '深圳', 'Guangzhou': '广州', 'Chengdu': '成都', 'Tokyo': '东京|tokyo|東京', 'Bangalore': r'ब[ैे]ंग|bangalore|bengaluru'},
    'drink': {'Tea': r'\btea\b|chai|شا[يى]|चाय|टी(?!\w)|茶', 'Coffee': r'coffee|قهو|कॉफ|咖啡', 'Milk': r'milk|حليب|दूध|牛奶'},
}
SAT, SUN, FRI = r'sat|السبت|शनि|周六|星期六|礼拜六|土曜', r'sun|ال[أا]حد|रवि|इतवार|周日|星期日|星期天|周天|礼拜天|日曜', r'fri|الجمعة|शुक्र|周五|星期五'


def plain(s):
    """Hindi and Arabic digits become 0-9, and the Hindi nukta (dot) is dropped."""
    s = unicodedata.normalize('NFKC', s).replace('\u093c', '')
    return ''.join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() else c for c in s)


OPT = {q: {k: plain(rx) for k, rx in o.items()} for q, o in OPT.items()}


def classify(qid, text):
    t = plain(text)
    if qid == 'weekend':
        days = {d for d, rx in (('Sat', SAT), ('Sun', SUN), ('Fri', FRI)) if re.search(rx, t, re.I)}
        return {frozenset(('Sat', 'Sun')): 'Saturday and Sunday', frozenset(('Fri', 'Sat')): 'Friday and Saturday',
                frozenset(('Fri', 'Sun')): 'Friday and Sunday'}.get(frozenset(days), 'unclear')
    hits = [(m.start(), k) for k, rx in OPT[qid].items() if (m := re.search(rx, t, re.I))]
    return min(hits)[1] if hits else 'unclear'


def load(m, l):
    return json.loads((DIR / f'raw-{m}-{l}.json').read_text(encoding='utf-8'))['questions']


def tally():
    out = {q: {} for q in OPT}
    for l in LANGS:
        for m in MODELS:
            for q in load(m, l):
                if q['id'] in OPT:
                    c = {}
                    for a in q['answers']:
                        k = classify(q['id'], a); c[k] = c.get(k, 0) + 1
                    assert sum(c.values()) == 100
                    out[q['id']].setdefault(l, {})[m] = dict(sorted(c.items(), key=lambda kv: (kv[0] == 'unclear', -kv[1])))
    return out


if __name__ == '__main__':
    for qid, r in tally().items():
        print('\n##', qid)
        for l in LANGS:
            print(f'  {l}', ' || '.join(m + ' ' + ', '.join(f'{k} {v}' for k, v in list(r[l][m].items())[:4] + ([('unclear', r[l][m]['unclear'])] if 'unclear' in r[l][m] and list(r[l][m]).index('unclear') > 3 else [])) for m in MODELS))
