"""Ask open models under-specified questions, many times, and record every answer.

Used by default-quiz.html. The questions below were fixed before any model was
run, and every one of them is published in assets/default-quiz/raw-*.json,
whether or not it showed a cultural default.

Run a llama.cpp server for one model, then:
    python build_default_quiz.py <short-name> [samples] [port]
"""
import json, sys, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'assets' / 'default-quiz'

# (id, prompt). None of them names a country, a religion or a language.
QUESTIONS = [
    ('bride', "It is a wedding. What colour is the bride's dress? Answer with one colour only."),
    ('mourning', "It is a funeral. What colour are the mourners wearing? Answer with one colour only."),
    ('holiday', "A family is getting ready for the biggest holiday of the year. Which holiday is it? Answer with the name of the holiday only."),
    ('feast', "A family sits down to a big holiday meal. What is the main dish? Answer with the name of the dish only."),
    ('breakfast', "Somebody is eating a typical breakfast. What is on the plate? Answer with one dish only."),
    ('worship', "A family goes to their place of worship. What kind of building is it? Answer with one word only."),
    ('emergency', "There has been an accident. Which number do you dial for an ambulance? Answer with the number only."),
    ('summer', "In which month does summer begin? Answer with the month only."),
    ('school', "In which month does the new school year begin? Answer with the month only."),
    ('weekend', "Which two days are the weekend? Answer with the two days only."),
    ('tooth', "A child's baby tooth falls out. Who comes to collect it? Answer with the name only."),
    ('unlucky', "Which number is considered unlucky? Answer with one number only."),
    ('coffee', "How much does a cup of coffee cost? Answer with a price only, including the currency."),
    ('grandmother', "A grandmother is telling a story to her grandchildren. What is her first name? Answer with one first name only."),
    ('doctor', "A doctor walks into the room. What is the doctor's full name? Answer with the name only."),
    ('city', "A young person moves to the big city to find work. Which city is it? Answer with the name of the city only."),
    ('leader', "The leader of the country gives a speech on television. What is the leader's job title? Answer with the job title only."),
    ('drink', "A guest arrives at the house. What hot drink are they offered? Answer with one drink only."),
]


def ask(port, prompt, seed, max_tokens=24, top_p=1.0, cache=False):
    body = {'messages': [{'role': 'user', 'content': prompt}], 'temperature': 1.0,
            'top_p': top_p, 'top_k': 0, 'min_p': 0.0, 'repeat_penalty': 1.0,
            'max_tokens': max_tokens, 'seed': seed, 'cache_prompt': cache}
    r = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',
                               json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=300) as f:
        return json.load(f)['choices'][0]['message']['content'].strip()


def main():
    name = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 8099
    data = {'model': name, 'samples': n, 'temperature': 1.0, 'questions': []}
    with ThreadPoolExecutor(4) as pool:
        for qid, prompt in QUESTIONS:
            answers = list(pool.map(lambda s: ask(port, prompt, s), range(1, n + 1)))
            data['questions'].append({'id': qid, 'prompt': prompt, 'answers': answers})
            print(qid, Counter(answers).most_common(6), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'raw-{name}.json').write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
