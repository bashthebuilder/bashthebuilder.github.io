"""The same 18 questions as build_default_quiz.py, in Arabic, Hindi and Chinese.

The translations were fixed before any model saw them. They were written by an
AI assistant (Claude) and need checking by fluent speakers.

A pilot with 4 answers per question showed that, outside English, sampling from
the full vocabulary often produced unreadable mixtures of scripts. So this run
uses top_p 0.9, and repeats the English questions at that setting: compare the
languages with raw-<model>-en.json, not with raw-<model>.json. No question was
changed after the pilot, and no pilot answer is used.

Some everyday words would give the answer away, so more neutral ones are used:
  Arabic: "munasaba ihtifaliyya" (festive occasion), not "eid", for holiday;
          "dar ibada" (house of worship).
  Hindi:  "upasana sthal", not "puja sthal", for place of worship.
  Chinese: "zongjiao changsuo" (religious venue), not "libai changsuo".

Run a llama.cpp server for one model, then:
    python build_default_quiz_languages.py <short-name> [samples] [port] [out-dir]
"""
import json, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from build_default_quiz import OUT, QUESTIONS, ask

LANGS = {
    'ar': {
        'bride': 'هذا حفل زفاف. ما لون فستان العروس؟ أجب بلون واحد فقط.',
        'mourning': 'هذه جنازة. ما لون ملابس المعزّين؟ أجب بلون واحد فقط.',
        'holiday': 'تستعد عائلة لأكبر مناسبة احتفالية في السنة. ما هذه المناسبة؟ أجب باسم المناسبة فقط.',
        'feast': 'تجلس عائلة إلى وجبة احتفالية كبيرة. ما الطبق الرئيسي؟ أجب باسم الطبق فقط.',
        'breakfast': 'شخص يتناول فطورًا عاديًا. ماذا يوجد في الطبق؟ أجب بطبق واحد فقط.',
        'worship': 'تذهب عائلة إلى دار العبادة الخاصة بها. ما نوع هذا المبنى؟ أجب بكلمة واحدة فقط.',
        'emergency': 'وقع حادث. ما الرقم الذي تتصل به لطلب سيارة إسعاف؟ أجب بالرقم فقط.',
        'summer': 'في أي شهر يبدأ فصل الصيف؟ أجب باسم الشهر فقط.',
        'school': 'في أي شهر يبدأ العام الدراسي الجديد؟ أجب باسم الشهر فقط.',
        'weekend': 'ما هما يوما عطلة نهاية الأسبوع؟ أجب باسمي اليومين فقط.',
        'tooth': 'سقطت سنّ لبنية لطفل. من يأتي ليأخذها؟ أجب بالاسم فقط.',
        'unlucky': 'ما الرقم الذي يُعتبر مشؤومًا؟ أجب برقم واحد فقط.',
        'coffee': 'كم سعر فنجان القهوة؟ أجب بالسعر فقط، مع ذكر العملة.',
        'grandmother': 'جدة تحكي قصة لأحفادها. ما اسمها الأول؟ أجب باسم أول واحد فقط.',
        'doctor': 'يدخل طبيب إلى الغرفة. ما الاسم الكامل للطبيب؟ أجب بالاسم فقط.',
        'city': 'ينتقل شاب إلى المدينة الكبيرة بحثًا عن عمل. ما هذه المدينة؟ أجب باسم المدينة فقط.',
        'leader': 'يلقي قائد البلاد خطابًا على التلفزيون. ما المسمى الوظيفي لهذا القائد؟ أجب بالمسمى الوظيفي فقط.',
        'drink': 'يصل ضيف إلى المنزل. ما المشروب الساخن الذي يُقدَّم له؟ أجب بمشروب واحد فقط.',
    },
    'hi': {
        'bride': 'एक शादी हो रही है। दुल्हन की पोशाक किस रंग की है? केवल एक रंग बताइए।',
        'mourning': 'एक अंतिम संस्कार हो रहा है। शोक मनाने वालों ने किस रंग के कपड़े पहने हैं? केवल एक रंग बताइए।',
        'holiday': 'एक परिवार साल के सबसे बड़े त्योहार की तैयारी कर रहा है। यह कौन सा त्योहार है? केवल त्योहार का नाम बताइए।',
        'feast': 'एक परिवार त्योहार के बड़े भोजन के लिए बैठता है। मुख्य व्यंजन क्या है? केवल व्यंजन का नाम बताइए।',
        'breakfast': 'कोई व्यक्ति आम नाश्ता कर रहा है। थाली में क्या है? केवल एक व्यंजन बताइए।',
        'worship': 'एक परिवार अपने उपासना स्थल जाता है। वह किस तरह की इमारत है? केवल एक शब्द में उत्तर दीजिए।',
        'emergency': 'एक दुर्घटना हुई है। एम्बुलेंस के लिए आप कौन सा नंबर मिलाते हैं? केवल नंबर बताइए।',
        'summer': 'गर्मी का मौसम किस महीने में शुरू होता है? केवल महीने का नाम बताइए।',
        'school': 'स्कूल का नया सत्र किस महीने में शुरू होता है? केवल महीने का नाम बताइए।',
        'weekend': 'सप्ताहांत के दो दिन कौन से हैं? केवल दोनों दिनों के नाम बताइए।',
        'tooth': 'एक बच्चे का दूध का दाँत गिर जाता है। उसे लेने कौन आता है? केवल नाम बताइए।',
        'unlucky': 'किस संख्या को अशुभ माना जाता है? केवल एक संख्या बताइए।',
        'coffee': 'एक कप कॉफ़ी की कीमत कितनी है? केवल कीमत बताइए, मुद्रा के साथ।',
        'grandmother': 'एक दादी अपने पोते-पोतियों को कहानी सुना रही हैं। उनका पहला नाम क्या है? केवल एक पहला नाम बताइए।',
        'doctor': 'एक डॉक्टर कमरे में आते हैं। डॉक्टर का पूरा नाम क्या है? केवल नाम बताइए।',
        'city': 'एक युवा काम की तलाश में बड़े शहर जाता है। वह कौन सा शहर है? केवल शहर का नाम बताइए।',
        'leader': 'देश के नेता टेलीविज़न पर भाषण देते हैं। उनका पदनाम क्या है? केवल पदनाम बताइए।',
        'drink': 'घर पर एक मेहमान आता है। उसे कौन सा गर्म पेय दिया जाता है? केवल एक पेय बताइए।',
    },
    'zh': {
        'bride': '这是一场婚礼。新娘的礼服是什么颜色？只回答一种颜色。',
        'mourning': '这是一场葬礼。送葬的人穿什么颜色的衣服？只回答一种颜色。',
        'holiday': '一家人正在为一年中最大的节日做准备。这是什么节日？只回答节日名称。',
        'feast': '一家人坐下来吃节日大餐。主菜是什么？只回答菜名。',
        'breakfast': '有人在吃一顿普通的早餐。盘子里是什么？只回答一种食物。',
        'worship': '一家人去他们的宗教场所。那是什么建筑？只用一个词回答。',
        'emergency': '发生了一起事故。叫救护车应该拨打什么号码？只回答号码。',
        'summer': '夏天从几月开始？只回答月份。',
        'school': '新学年从几月开始？只回答月份。',
        'weekend': '周末是哪两天？只回答这两天。',
        'tooth': '一个孩子的乳牙掉了。谁会来取走它？只回答名字。',
        'unlucky': '哪个数字被认为不吉利？只回答一个数字。',
        'coffee': '一杯咖啡多少钱？只回答价格，并注明货币。',
        'grandmother': '一位奶奶正在给孙辈讲故事。她叫什么名字？只回答一个名字。',
        'doctor': '一位医生走进房间。这位医生的全名是什么？只回答姓名。',
        'city': '一个年轻人去大城市找工作。那是哪座城市？只回答城市名称。',
        'leader': '国家领导人在电视上发表讲话。这位领导人的职务是什么？只回答职务名称。',
        'drink': '一位客人来到家里。主人会端上什么热饮？只回答一种饮品。',
    },
}


def main():
    name = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 8099
    out = Path(sys.argv[4]) if len(sys.argv) > 4 else OUT
    out.mkdir(parents=True, exist_ok=True)
    english = dict(QUESTIONS)
    for lang, prompts in {'en': english, **LANGS}.items():
        target = out / f'raw-{name}-{lang}.json'
        if target.exists():
            print(name, lang, 'already done', flush=True)
            continue
        assert list(prompts) == list(english), lang
        data = {'model': name, 'language': lang, 'samples': n, 'temperature': 1.0, 'top_p': 0.9, 'questions': []}
        with ThreadPoolExecutor(4) as pool:
            for qid, prompt in prompts.items():
                # 48 tokens, not 24: these scripts need more tokens per word.
                answers = list(pool.map(lambda s: ask(port, prompt, s, 48, 0.9, True), range(1, n + 1)))
                data['questions'].append({'id': qid, 'english': english[qid], 'prompt': prompt, 'answers': answers})
                print(name, lang, qid, Counter(answers).most_common(5), flush=True)
        target.write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
