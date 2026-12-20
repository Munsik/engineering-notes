"""Independent single-passage yes/no probes. No expected answer enters the prompt."""
import csv
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import probe

MODEL = "gemma4:31b"


def tasks(explain=False, holdout=False, root=probe.ROOT):
    source = "holdout.tsv" if holdout else "scenarios.tsv"
    with (HERE/source).open() as stream:
        questions = list(csv.DictReader(stream, delimiter="\t"))
    passages = {(r["slug"],r["lang"]): p for r,p in probe.tasks(root)}
    if holdout:
        slugs = {q["slug"] for q in questions}
        if len(slugs)!=7 or len(questions)!=21 or any(
            {q["expected"] for q in questions if q["slug"]==slug}!=set("YNU") for slug in slugs
        ):
            raise ValueError("expected three distinct decisions per revised note")
    elif [q["slug"] for q in questions] != [s for s,l in passages if l=="ko"]:
        raise ValueError("inventory")
    for q,lang in ((q,l) for q in questions for l in ("ko","en")):
        slug = q["slug"]
        old = passages[slug,lang]
        passage = old[len(probe.PROMPTS[lang])+2:].rsplit("\n\n", 1)[0]
        head = ("다음 글만 읽고 질문에 예라면 Y, 아니면 N, 판단에 필요한 조건이 빠졌으면 U로만 답하세요."
                if lang=="ko" else "Based only on the passage, answer Y for yes, N for no, or U if the information needed to decide is missing.")
        prompt = head + "\n\n" + passage + "\n\n" + q[lang]
        if explain:
            head = ("질문에 예라면 Y, 아니라면 N, 글의 정보로 판단할 수 없으면 U를 고릅니다. 글에 근거해 이유 한 문장을 먼저 쓰세요. 마지막 줄에는 Y, N, U 중 선택한 한 글자만 쓰세요."
                    if lang=="ko" else "Decide whether the answer to the question is yes (Y), no (N), or unknown from the text (U). First write one sentence of evidence from the passage. On the last line write only the letter Y, N or U.")
            prompt = head + "\n\n" + passage + "\n\n" + q[lang]
        yield slug,lang,prompt,hashlib.sha256(prompt.encode()).hexdigest(),q["expected"]


def run(file,explain,holdout):
    prev = {r["hash"] for r in map(json.loads,file.read_text().splitlines())} if file.exists() else set()
    with urlopen("http://127.0.0.1:11434/api/tags",timeout=10) as res:
        digest = next(m["digest"] for m in json.load(res)["models"] if m["name"]==(MODEL if explain else probe.MODEL))
    for slug,lang,prompt,h,_ in tasks(explain,holdout):
        if h in prev:
            continue
        request = dict(model=MODEL if explain else probe.MODEL, prompt=prompt, stream=False, think=False,
                       format={"type":"string","enum":["Y","N","U"]},
                       options=dict(temperature=0, seed=93, num_ctx=2048, num_predict=12))
        if explain:
            request.pop("format")
            request["options"]["num_predict"] = 128
        req = Request("http://127.0.0.1:11434/api/generate",data=json.dumps(request).encode(),
                      headers={"Content-Type":"application/json"})
        with urlopen(req,timeout=120) as res:
            result=json.load(res)
        row=dict(slug=slug, lang=lang, hash=h, model=digest, answer="")
        if explain:
            row["text"] = result["response"].strip()
            row["answer"] = letter(row["text"])
            row["stop"] = result["done_reason"]
        else:
            row["answer"] = json.loads(result["response"])
        with file.open("a") as out:
            print(json.dumps(row,ensure_ascii=False),file=out)


def letter(text):
    last = text.splitlines()[-1].strip(" .-*[]()`")
    return last if last in ("Y","N","U") else "?"


def check(file,explain,holdout=False):
    records = [json.loads(line) for line in file.read_text().splitlines()]
    counts = {"ko":0, "en":0}
    mismatches = set()
    for (slug,lang,_,h,target),row in zip(tasks(explain,holdout),records,strict=True):
        if (row["slug"],row["lang"],row["hash"]) != (slug,lang,h) or (row["answer"]!=letter(row["text"]) if explain else row["answer"] not in ("Y","N","U")):
            raise ValueError(row)
        if row["answer"]==target:
            counts[lang]+=1
        else:
            mismatches.add(slug)
            print(slug,lang,target,row["answer"])
    if len(records)!=(42 if holdout else 206) or len({r["model"] for r in records})!=1:
        raise ValueError("expected complete responses from one model")
    print("Model agreement with editorial decisions",counts,"of",len(records)//2,"each. Mismatched pairs",len(mismatches))


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1] in ("short","explain","holdout"):
        run(Path(sys.argv[2]), sys.argv[1]!="short", sys.argv[1]=="holdout")
    else:
        check(HERE/"responses.jsonl",False)
        check(HERE/"explain.jsonl",True)
        check(HERE/"holdout.jsonl",True,True)
