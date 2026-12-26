"""Make a self-contained reader exercise. Neither answer keys nor model output are embedded."""
from pathlib import Path
from html import unescape
import json
import random
import sys
import probe

def build():
    groups = {'ko':[], 'en':[]}
    for task,prompt in probe.tasks():
        lang = task['lang']
        passage,q = prompt[len(probe.PROMPTS[lang])+2:].rsplit('\n\n',1)
        groups[lang].append(dict(id=task['slug'],ref=task['prompt_sha256'],q=q,
                                 text=unescape(passage.replace(chr(96),''))))
    for values in groups.values():
        random.Random(1219).shuffle(values)
    if len(groups['ko']) != 103 or [x['id'] for x in groups['ko']] != [x['id'] for x in groups['en']]:
        raise ValueError('Unexpected task inventory')
    template = (probe.HERE/'session.html').read_text()
    return template.replace('/*DATA*/null',json.dumps(groups,ensure_ascii=False).replace('<',r'\u003c'))

if __name__ == '__main__':
    Path(sys.argv[1]).write_text(build())
