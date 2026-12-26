"""Fresh section-level reading probes. Reference labels are never sent to the reader."""
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = 'gemma4:31b'
CASES = [
    ("여러 role이 합쳐질 때","When several roles combine","Y",
     "두 역할이 각기 다른 부서의 문서를 허용해도 한 역할의 허용 필드가 다른 부서에 보일 수 있나요?",
     "Can a field allowed by one role appear on another department's documents if each role grants a different department?"),
    ("성능","Performance","N",
     "급여 평균이 null인 조건에서 시간이 더 짧으면 같은 계산을 더 빨리 했다고 발표해도 될까요?",
     "A faster run returned a null mean salary. Can we report that it performed the same calculation faster?"),
    ("Elasticsearch audit과 Kibana audit","Elasticsearch audit and Kibana audit","U",
     "특정 검색의 허용 이벤트가 두 건입니다. 그 검색의 결과에 문서 0이 있었나요?",
     "There are two grants for a particular search. Was document 0 in that response?"),
    ("담당자가 바뀔 때","When the owner changes","N",
     "정기 교체 중 새 키로 수동 요청에 성공했습니다. 이 결과만으로 이전 키를 지금 폐기해도 될까요?",
     "During routine rotation the new key passed a manual check. Is this alone enough to retire the old key now?"),
    ("외부 AI 서비스","External AI services","U",
     "특정 요청에 대해 허용 지역 정책만 제출했습니다. 그 요청을 실제로 도쿄에서 처리했나요?",
     "Only a regional policy was submitted for one request. Was that request actually processed in Tokyo?")
]


def tasks(rev=None):
    for i,(ko,en,label,q1,q2) in enumerate(CASES,1):
        for lang,section,q in (("ko",ko,q1),("en",en,q2)):
            directory = ROOT/"src/content/docs"/("en" if lang=="en" else "")/"access"
            source, = directory.glob(f"0{i}-*.md")
            raw = source.read_text() if not rev else subprocess.check_output(
                ["git", "show", rev+":"+str(source.relative_to(ROOT))], cwd=ROOT).decode()
            text = raw.split("\n## "+section+"\n",1)[1].split("\n## ",1)[0]
            excerpt = re.sub(r"\[([^\]]+)\]\([^)]+\)",r"\1",text).strip()
            intro = ("발췌문만 사용하세요. 근거를 한 문장으로 적고 마지막 줄에 예는 Y, 아니요는 N, 정보 부족은 U를 쓰세요."
                     if lang == "ko" else "Use only the excerpt. Give one sentence of evidence. On the last line write Y for yes, N for no or U for insufficient evidence.")
            prompt = "\n\n".join((intro,excerpt,q))
            yield i, lang, prompt, label


def capture(file):
    with urlopen("http://127.0.0.1:11434/api/tags",timeout=10) as res:
        digest = next(m["digest"] for m in json.load(res)["models"] if m["name"]==MODEL)
    with file.open("x") as out:
        for i,lang,prompt,_ in tasks():
            body = dict(model=MODEL, prompt=prompt, stream=False, think=False,
                        options=dict(temperature=0,seed=93,num_ctx=4096,num_predict=160))
            req = Request("http://127.0.0.1:11434/api/generate", data=json.dumps(body).encode(),
                          headers={"Content-Type":"application/json"})
            with urlopen(req,timeout=180) as response:
                data = json.load(response)
            row = dict(article=i,language=lang,model=digest,prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                       text=data["response"].strip(),stop=data["done_reason"])
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)


def score(file,rev=None):
    matches = 0
    for (i,lang,prompt,label), row in zip(tasks(rev),map(json.loads,file.read_text().splitlines()),strict=True):
        if (i,lang,hashlib.sha256(prompt.encode()).hexdigest())!=(row["article"],row["language"],row["prompt_sha256"]):
            raise ValueError((i,lang,"passage changed"))
        answer = row["text"].splitlines()[-1].strip(" .*")
        matches += answer==label
        print(i,lang,label,answer,row["stop"])
    print(matches,"of 10 decisions agreed with the reference labels. This is a model probe.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--history"]:
        score(HERE/"first-read.jsonl","b9129e063dd92fb01c12fb5d9a581dda10103f42")
        score(HERE/"reader.jsonl","0c0e6a733800f76fac46f0581b1d1fc3e4114777")
        raise SystemExit
    file = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"reader.jsonl"
    if len(sys.argv)>1:
        capture(file)
    score(file)
