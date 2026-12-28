"""Check what the reader actually sees against the bilingual case inputs.

This checks visible values, including three-state flags, time offsets and
localized operation names. The scoring logic is tested separately by policy.py.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT/"src/content/docs"
CODES = {
    (5, "op"): {1: ("조회", "View"), 2: ("사내 저장", "Save internally"),
                3: ("외부 전송", "Send externally")},
    (13, "limited"): {0: ("지급 요청", "Payment"), 1: ("잔액 조회", "Balance check")},
    (17, "violation"): {0: ("정상 대조군", "Normal controls"), 1: ("위반 시험", "Violation tests")},
}


def represents(n, lang, field, value, shown):
    if (n, field) in CODES:
        return shown == CODES[n, field][value][lang]
    if value is None:
        return shown.endswith((" 미확인", " unknown")[lang])
    if field == "minute" and n in (4,25):
        hour, minute = divmod((540 if n==4 else 1320)+value,60)
        return shown == ("실행 시각 ", "Action at ")[lang]+f"{hour:02}:{minute:02}"
    if field == "remaining" and n in (14,25):
        if value == 0:
            return shown == ("승인 기한 만료", "Expired")[lang]
        if value < 0:
            return shown == (f"만료 후 {-value}분", f"{-value} min past expiry")[lang]
        return shown == (f"{value}분 남음",f"{value} min left")[lang]
    word = shown.split()[-1]
    if word == str(value):
        return True
    choices = ({"예":1, "아니요":0, "있음":1, "없음":0}, {"yes":1,"no":0})
    return choices[lang].get(word)==value


def verify():
    cases = cells = 0
    for n in range(3,37):
        path, = (ROOT/"labs/security/decisions").glob(f"{n:02}-*/plan.json")
        plan = json.loads(path.read_text())
        article, = [p for p in DOCS.glob("security*/**/[0-9][0-9]-*.md")
                    if f'id="decision-{n:02}"' in p.read_text()]
        for lang,p in enumerate((article, DOCS/"en"/article.relative_to(DOCS))):
            lines = p.read_text().splitlines()
            for k, names in plan["cases"].items():
                prefix = f"| {names[lang]} ({k}) | "
                row, = [line for line in lines if line.startswith(prefix)]
                values = row.removeprefix(prefix).removesuffix(" |").split(" · ")
                cases += 1
                for field, v, shown in zip(plan["fields"], plan["inputs"][k], values, strict=True):
                    if not represents(n, lang, field, v, shown):
                        raise ValueError((n, lang, k, field, v, shown))
                    cells += 1
    if cases != 496:
        raise ValueError(cases)
    print(cases,"localized input rows,",cells,"values")


if __name__ == "__main__":
    verify()
