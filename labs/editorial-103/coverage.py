"""Cross-check the bilingual review sheets against the exact working tree, offline.

No source is deemed authoritative or semantically correct by this script.
Run with --rows for a per-pair CSV, or --passages for line references in JSONL.
"""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

BASE = Path(__file__).resolve().parents[2]
DOCS = BASE/'src/content/docs'
PLANS = BASE/'planning'
REVIEWS = PLANS/'reviews'
COLUMNS = ('slug','ko_outline','en_outline','questions','sources','challenge',
           'takeaways','security','external_links_per_language','images_per_language',
           'ko_sha256','en_sha256')


def require(test, detail):
    if not test:
        raise ValueError(detail)


def sheet(stem):
    indexed = {}
    for number, line in enumerate((REVIEWS/(stem+'.md')).read_text().splitlines(), 1):
        links = re.findall(r'\[(?:한|영)\]\(\.\./\.\./src/content/docs/([^)]+\.md)\)',line)
        if not links:
            continue
        require(len(links)==2 and links[1]=='en/'+links[0], (stem,number,links))
        require(links[0] not in indexed, ('duplicate',stem,number))
        indexed[links[0]] = (number,line)
    return indexed


def quote(text):
    require(text.count('id="key-takeaway"')==1, 'missing or repeated takeaway')
    block = text.split('id="key-takeaway"')[1].split('</aside>')[0]
    matches = re.findall(r'\*\*([^\n]+?)\*\*',block)
    require(len(matches)==1, 'expected one decision')
    return matches[0].replace('|',r'\|')


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def passages(slug, lang, text):
    # Coverage inventory, including table rows and code lines omitted by prose matching.
    fence = None
    section = ''
    for n, line in enumerate(text.splitlines(),1):
        if line.startswith('```'):
            fence = None if fence is not None else (line[3:].strip() or 'plain')
            continue
        if not line.strip():
            continue
        if fence is None and line.startswith('#'):
            section=line.lstrip('# ').strip()
        yield dict(article=slug, lang=lang, line=n, sha256=digest(line),
                   type=('code:'+fence if fence is not None else 'table' if line.startswith('|') else 'text'),
                   section=section, links=re.findall(r'\]\((https?://[^ )]+)',line))
    require(fence is None, ('open fence',slug,lang))


def inspect():
    pages = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob('[0-9][0-9]-*.md')
             if p.relative_to(DOCS).parts[0]!='en'}
    english = {p.relative_to(DOCS/'en').as_posix() for p in (DOCS/'en').rglob('[0-9][0-9]-*.md')}
    special = {p for p in pages if p.startswith(('security/','security-detection/'))}
    require(len(pages)==103 and len(special)==36 and pages==english, 'inventory changed')
    guides = [sheet(name) for name in ('reader-decisions-103','sources-103','review-103',
                                       'site-editorial-103','security-editorial-01-36')]
    for rows in guides[:4]:
        require(set(rows)==pages,sorted(pages ^ set(rows)))
    require(set(guides[4])==special,'security coverage')
    require(len(re.findall(r'^- \[ \] ',(PLANS/'ARTICLE-CHECKLIST.md').read_text(),re.M))==54,
            'review the criteria when the checklist changes')
    require('export const upcomingTopics = [];' in (BASE/'src/site-upcoming.mjs').read_text(),
            'upcoming list changed, check for overlap')
    for slug in sorted(pages):
        pair = [(DOCS/prefix/slug).read_text() for prefix in ('','en')]
        review = [table.get(slug, ('','')) for table in guides]
        question = review[0][1].split(' | ')
        require(len(question)==4 and all(phrase.endswith('?') for phrase in question[1:3]),slug)
        require(question[1][:-1] in review[2][1],('first question changed',slug))
        heads = [quote(t) for t in pair]
        require(review[3][1].endswith(' | '+' | '.join(heads)+' |'),('takeaway drift',slug))
        refs,images,lines=[],[],[]
        for prefix,text in zip(('', 'en'),pair):
            directory=DOCS/prefix/Path(slug).parent
            entry=']('+Path(slug).stem + '/)'
            index=(directory/'index.md').read_text().splitlines()
            lines.append(next(i for i,line in enumerate(index,1) if entry in line))
            front=text.split('---',2)[1]
            require(all(re.search(r'^'+key+': .+',front,re.M) for key in ['title','description']),slug)
            require(not re.search(r'^draft:\s*true',front,re.M),slug)
            require('](#key-takeaway)' in text.split('id="key-takeaway"')[0],('entry',slug))
            links=re.findall(r'\]\((https?://[^ )\n]+)',text)
            refs.append(set(links))
            images.append([(directory/u).resolve().relative_to(BASE).as_posix()
                           for u in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',text)])
        if refs[0]!=refs[1]:
            # These language-specific notes point to the exact same primary observations.
            link='https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/'
            require(refs[0]-refs[1]=={link+'README.ko.md'} and refs[1]-refs[0]=={link+'README.md'},
                    ('source set',slug,refs[0]^refs[1]))
            for name in ('README.ko.md','README.md'):
                folder=Path(__file__).parent/'esql-limits'
                note=(folder/name).read_text()
                for trial in ('run1.json','run2.json'):
                    require(f']({trial})' in note and (folder/trial).is_file(), (name,trial))
        require(images[0]==images[1],('images',slug))
        require(all((BASE/p).is_file() for p in images[0]),slug)
        yield (slug,*lines,*(r[0] for r in review),len(refs[0]),len(images[0]),
               *(digest(t) for t in pair)), pair


if __name__=='__main__':
    mode=sys.argv[1:]
    require(mode in ([],['--rows'],['--passages']), 'usage: coverage.py [--rows|--passages]')
    pairs=list(inspect())
    if mode==['--rows']:
        w=csv.writer(sys.stdout)
        w.writerow(COLUMNS)
        w.writerows(row for row,_ in pairs)
    elif mode==['--passages']:
        for row,pair in pairs:
            for lang,text in zip(('ko','en'),pair):
                for item in passages(row[0],lang,text):
                    print(json.dumps(item,ensure_ascii=False))
    else:
        print(len(pairs),'pairs,',sum(bool(r[7]) for r,_ in pairs),'security,',
              sum(bool(r[9]) for r,_ in pairs),'illustrated')
        print('Question pairs, source and review entries, takeaway wording, index links and asset order checked.')
