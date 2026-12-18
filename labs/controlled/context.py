"""Fresh generations against a saved ranking, with a missing-evidence control."""

import json
from pathlib import Path

import requests
from retrieval import base, generator, parts, post
from signals import output

# Targets defined before generation. One sufficient section per answerable query.
cases = [
    (
        "vpn-win#3",
        "SecureLink 한 계정으로 동시에 접속할 수 있는 장치는 몇 대인가요?",
        "두 대",
    ),
    (
        "db-access#1",
        "운영 데이터베이스를 읽을 때 어떤 게이트웨이를 거쳐야 하나요?",
        "DBGate",
    ),
    (
        "deploy-pipeline#4",
        "Orbit에서 이전 이미지로 롤백하면 데이터베이스 변경도 되돌아가나요?",
        "아니요",
    ),
    ("backup#4", "CorpSync 개인 용량 한도는 몇 GB인가요?", "100GB"),
    ("oncall#2", "호출을 확인하지 않으면 몇 분 뒤에 부 당직자에게 넘어가나요?", "10분"),
    (
        "incident-sev#4",
        "SEV2 복구 후 며칠 안에 사후 검토 문서를 써야 하나요?",
        "5영업일",
    ),
    (
        "meeting-room#1",
        "시작 후 몇 분간 아무도 체크인하지 않으면 예약이 자동으로 풀리나요?",
        "10분",
    ),
    (None, "사내 식당 이번 주 메뉴를 알려 주세요.", "근거 없음"),
]
instructions = """주어진 사내 문서에 명시된 정보로만 답하세요. JSON 객체 하나를 반환하세요. answer는 핵심 답만 짧게 쓰고 예/아니요 질문에는 예 또는 아니요로 답하세요. id는 근거 절 ID 한 개, quote는 그 절의 원문 문장 한 개를 그대로 복사하세요. 답이 없으면 answer는 근거 없음, id와 quote는 빈 문자열로 쓰세요."""
schema = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in ["answer", "id", "quote"]},
    "required": ["answer", "id", "quote"],
}


def run():
    digest = next(
        x["digest"]
        for x in requests.get(base + "tags", timeout=5).json()["models"]
        if x["name"] == generator
    )
    assert (
        digest
        == json.loads(Path("../replay/results/models.json").read_text())["digests"][
            generator
        ]
    )
    for r in (1, 2):
        ranks = json.loads(Path(f"../replay/results/rank{r}.json").read_text())[
            "models"
        ]["bge-m3:latest"]["rows"][36:]
        rows = []
        for i, (gold, q, expected) in enumerate(cases):
            ids = ranks[i]["rrf"]
            assert gold is None or gold == ids[0]
            for cond in (
                ["one", "ten", "absent"] if r == 1 else ["absent", "ten", "one"]
            ):
                # For the negative arm remove all sections of the source document.
                selected = {
                    "one": ids[:1],
                    "ten": ids,
                    "absent": [
                        x
                        for x in ids
                        if not gold or x.split("#")[0] != gold.split("#")[0]
                    ],
                }[cond]
                prompt = (
                    instructions
                    + "\n"
                    + "\n".join("[" + key + "] " + parts[key] for key in selected)
                    + "\n질문: "
                    + q
                )
                a = post(
                    "chat",
                    {
                        "model": generator,
                        "messages": [{"role": "user", "content": prompt}],
                        "format": schema,
                        "think": False,
                        "stream": False,
                        "options": {
                            "temperature": 0,
                            "seed": 17,
                            "num_predict": 192,
                            "num_ctx": 8192,
                        },
                    },
                )
                text = a["message"]["content"]
                rows.append(
                    {
                        "question": q,
                        "gold": gold,
                        "expected": expected,
                        "condition": cond,
                        "ids": selected,
                        "response": text,
                        "stop": a["done_reason"],
                        "in_tokens": a["prompt_eval_count"],
                        "ns": a["total_duration"],
                    }
                )
                output(f"context{r}", {"digest": digest, "rows": rows})
                print(r, i, cond, text[:48])


if __name__ == "__main__":
    run()
