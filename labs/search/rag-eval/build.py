"""rag-eval 실험의 Kibana Dev Tools 요청을 만듭니다.

python3 build.py 를 실행하면 같은 폴더에 아래 두 파일이 생깁니다.
- setup.console: space, index, ingest pipeline, 질문 세트, tool, agent
- workflows.console: workflows/*.yaml 다섯 개를 저장하는 요청

corpus는 ../retrieval-layer/corpus.json(06, 07과 같은 가상 사내 IT 매뉴얼)을 씁니다.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CORPUS = json.loads((HERE.parent / "retrieval-layer" / "corpus.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
SPACE = "notes-96"
S = f"/s/{SPACE}"

EMBED = ".jina-embeddings-v5-text-small"
RERANK = ".jina-reranker-v3"

SEC_RERANK = ('FROM notes-96-sec METADATA _id, _index, _score | FORK (WHERE MATCH(passage, ?q) | SORT _score DESC | LIMIT 10) '
              '(WHERE MATCH(content, ?q) | SORT _score DESC | LIMIT 10) | FUSE | SORT _score DESC | LIMIT 10 '
              f'| RERANK ?q ON passage WITH {{"inference_id": "{RERANK}"}} | SORT _score DESC | LIMIT 3')
SEC_NORERANK = ('FROM notes-96-sec METADATA _id, _index, _score | FORK (WHERE MATCH(passage, ?q) | SORT _score DESC | LIMIT 10) '
                '(WHERE MATCH(content, ?q) | SORT _score DESC | LIMIT 10) | FUSE | SORT _score DESC | LIMIT 3')
DOC = ('FROM notes-96-doc METADATA _id, _index, _score | FORK (WHERE MATCH(body, ?q) | SORT _score DESC | LIMIT 10) '
       '(WHERE MATCH(content, ?q) | SORT _score DESC | LIMIT 10) | FUSE | SORT _score DESC | LIMIT 3')

SCORE_SCRIPT = """
String norm(def s){ return s == null ? '' : s.toString().replace('[','').replace(']','').trim(); }
List cites = new ArrayList();
if (ctx.citations != null) { for (def c : ctx.citations) { cites.add(norm(c)); } }
ctx.citations = cites;
String ans = ctx.answer == null ? '' : ctx.answer.toString();
boolean declined = ans.contains('찾지 못했') || (ctx.found != null && ctx.found == false);
ctx.declined = declined;
boolean hit = false;
if (ctx.relevant != null) { for (def c : cites) { if (ctx.relevant.contains(c)) { hit = true; } } }
ctx.cite_hit = hit;
boolean ok = true;
if (ctx.must != null) { for (def m : ctx.must) { boolean any = false; for (def alt : m.splitOnToken('|')) { if (ans.contains(alt)) { any = true; } } if (!any) { ok = false; } } }
ctx.must_ok = ok;
if (ctx.kind == 'unanswerable') { ctx.det_correct = declined && cites.size() == 0; } else { ctx.det_correct = (!declined) && hit && ok; }
if (ctx.judge_verdict != null) { ctx.judge_correct = ctx.judge_verdict == 'correct'; }
"""

TOOL_DESC = ("사내 IT 운영 매뉴얼(VPN, 계정, OTP, 배포, 배포 동결, DB 접근, 백업, 장애 등급, 당직, 로그 검색, 알림, 노트북, USB, 경비, "
             "회의실, 위키, Kubernetes 할당)을 검색합니다. 직원의 사내 IT 질문에 답하기 전에 씁니다.")
PARAM_DESC = "검색할 질문. 사용자의 질문을 그대로 넣습니다."
INSTRUCTIONS = """당신은 사내 IT 운영 매뉴얼로 직원 질문에 답합니다.
- 답하기 전에 검색 tool을 반드시 호출합니다. 검색은 최대 2번까지만 합니다.
- 검색 결과에 있는 내용만으로 답합니다. 결과에 답이 없으면 추측하지 말고 "매뉴얼에서 찾지 못했습니다."라고만 답합니다.
- 답에 쓴 근거 절의 ID를 citations에 모두 적습니다. 절 결과는 [vpn-win#3]처럼 ID가 앞에 붙어 있습니다. 문서 전체가 결과로 오면 doc_id와 "## 3." 같은 절 번호로 vpn-win#3 형식의 ID를 만듭니다.
- 한국어로 3문장 이내로 답합니다."""

KO = {"analyzer": {"ko": {"type": "custom", "tokenizer": "nori_tokenizer",
                          "filter": ["lowercase", "nori_part_of_speech", "nori_readingform"]}}}
ONE = {"number_of_shards": 1, "number_of_replicas": 0}


def req(out, line, body=None):
    if body is None:
        out.append(line + "\n")
    else:
        text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
        out.append(line + "\n" + text + "\n")


def setup():
    out = []
    req(out, "# 1. 실험용 space. 새 space는 trace 설정이 기본값입니다(내용 기록 꺼짐).")
    req(out, "POST kbn:/api/spaces/space",
        {"id": SPACE, "name": "notes-96 eval lab",
         "description": "engineering-notes RAG/agent evaluation test space. Delete after measurements.",
         "disabledFeatures": []})

    req(out, "# 2. 매뉴얼 index 두 개: 절 단위(notes-96-sec)와 문서 단위(notes-96-doc)")
    req(out, "PUT notes-96-sec", {"settings": {**ONE, "analysis": KO}, "mappings": {"properties": {
        "sid": {"type": "keyword"}, "doc_id": {"type": "keyword"}, "section": {"type": "integer"},
        "title": {"type": "text", "analyzer": "ko"}, "heading": {"type": "text", "analyzer": "ko"},
        "updated": {"type": "date"}, "passage": {"type": "text", "analyzer": "ko"},
        "content": {"type": "semantic_text", "inference_id": EMBED, "chunking_settings": {"strategy": "none"}}}}})
    req(out, "PUT notes-96-doc", {"settings": {**ONE, "analysis": KO}, "mappings": {"properties": {
        "doc_id": {"type": "keyword"}, "title": {"type": "text", "analyzer": "ko"}, "updated": {"type": "date"},
        "body": {"type": "text", "analyzer": "ko"},
        "content": {"type": "semantic_text", "inference_id": EMBED}}}})

    lines = []
    for s in CORPUS["sections"]:
        sid = f'{s["doc_id"]}#{s["section"]}'
        passage = f'[{sid}] {s["title"]} > {s["heading"]}\n{s["text"]}'
        lines.append(json.dumps({"index": {"_id": sid}}))
        lines.append(json.dumps({"sid": sid, "doc_id": s["doc_id"], "section": s["section"], "title": s["title"],
                                 "heading": s["heading"], "updated": s["updated"], "passage": passage,
                                 "content": passage}, ensure_ascii=False))
    req(out, "POST notes-96-sec/_bulk?refresh=true&filter_path=errors,items.*.error", "\n".join(lines))
    lines = []
    for d in CORPUS["docs"]:
        lines.append(json.dumps({"index": {"_id": d["id"]}}))
        lines.append(json.dumps({"doc_id": d["id"], "title": d["title"], "updated": d["updated"],
                                 "body": d["body"], "content": d["body"]}, ensure_ascii=False))
    req(out, "POST notes-96-doc/_bulk?refresh=true&filter_path=errors,items.*.error", "\n".join(lines))

    req(out, "# 3. 세 가지 검색 경로를 같은 질문으로 확인")
    for q, keep in ((SEC_RERANK, "sid, _score"), (SEC_NORERANK, "sid, _score"), (DOC, "doc_id, _score")):
        req(out, "POST _query?format=txt", {"query": q + " | KEEP " + keep,
                                            "params": [{"q": "운영 DB에서 데이터 좀 조회해야 합니다"}]})

    req(out, "# 4. 결정론적 검사(인용 절, 필수 표현, 거절)를 계산하는 ingest pipeline")
    req(out, "PUT _ingest/pipeline/notes-96-eval-score", {
        "description": "engineering-notes eval: deterministic checks",
        "processors": [{"set": {"field": "@timestamp", "value": "{{{_ingest.timestamp}}}", "override": False}},
                       {"script": {"lang": "painless", "source": SCORE_SCRIPT}}]})
    req(out, "POST _ingest/pipeline/notes-96-eval-score/_simulate?filter_path=docs.doc._source.cite_hit,docs.doc._source.must_ok,docs.doc._source.declined,docs.doc._source.det_correct,docs.doc._source.citations",
        {"docs": [
            {"_source": {"kind": "answerable", "answer": "기본 4시간, 최대 8시간입니다.", "citations": ["[db-access#2]"],
                         "found": True, "relevant": ["db-access#2"], "must": ["4시간", "8시간"]}},
            {"_source": {"kind": "answerable", "answer": "기본 4시간입니다.", "citations": ["db-access#1"], "found": True,
                         "relevant": ["db-access#2"], "must": ["4시간", "8시간"]}},
            {"_source": {"kind": "unanswerable", "answer": "매뉴얼에서 찾지 못했습니다.", "citations": [], "found": False,
                         "relevant": [], "must": []}}]})

    req(out, "# 5. 질문 세트, 답과 판정, 재채점, 점수 index")
    req(out, "PUT notes-96-eval-questions", {"settings": ONE, "mappings": {"properties": {
        "qid": {"type": "keyword"}, "kind": {"type": "keyword"}, "question": {"type": "text"},
        "reference": {"type": "text"}, "relevant": {"type": "keyword"}, "must": {"type": "keyword"}}}})
    req(out, "PUT notes-96-eval-results", {"settings": {**ONE, "default_pipeline": "notes-96-eval-score"},
                                            "mappings": {"properties": {
        "@timestamp": {"type": "date"}, "run_id": {"type": "keyword"}, "variant": {"type": "keyword"},
        "agent_id": {"type": "keyword"}, "agent_model": {"type": "keyword"}, "judge_model": {"type": "keyword"},
        "qid": {"type": "keyword"}, "kind": {"type": "keyword"}, "question": {"type": "text"},
        "reference": {"type": "text"}, "relevant": {"type": "keyword"}, "must": {"type": "keyword"},
        "answer": {"type": "text"}, "citations": {"type": "keyword"}, "found": {"type": "boolean"},
        "judge_verdict": {"type": "keyword"}, "judge_reason": {"type": "text"},
        "cite_hit": {"type": "boolean"}, "must_ok": {"type": "boolean"}, "declined": {"type": "boolean"},
        "det_correct": {"type": "boolean"}, "judge_correct": {"type": "boolean"},
        "execution_id": {"type": "keyword"}}}})
    req(out, "PUT notes-96-eval-judgments", {"settings": ONE, "mappings": {"properties": {
        "judge_run_id": {"type": "keyword"}, "rubric": {"type": "keyword"}, "source_run_id": {"type": "keyword"},
        "requested_connector_id": {"type": "keyword"}, "judge_model": {"type": "keyword"}, "agent_model": {"type": "keyword"}, "variant": {"type": "keyword"},
        "qid": {"type": "keyword"}, "kind": {"type": "keyword"}, "verdict": {"type": "keyword"},
        "det_correct": {"type": "boolean"}, "passages_found": {"type": "integer"},
        "unsupported_claims": {"type": "text"}, "reason": {"type": "text"},
        "execution_id": {"type": "keyword"}}}})
    req(out, "PUT notes-96-eval-scores", {"settings": ONE, "mappings": {"properties": {
        "@timestamp": {"type": "date"}, "run_id": {"type": "keyword"}, "judge_run_id": {"type": "keyword"},
        "variant": {"type": "keyword"}, "agent_model": {"type": "keyword"}, "n": {"type": "integer"},
        "correctness": {"type": "double"}, "citation_check": {"type": "double"}, "attribution": {"type": "double"},
        "execution_id": {"type": "keyword"}}}})
    lines = []
    for q in QUESTIONS:
        lines.append(json.dumps({"index": {"_id": q["qid"]}}))
        lines.append(json.dumps(q, ensure_ascii=False))
    req(out, "POST notes-96-eval-questions/_bulk?refresh=true&filter_path=errors,items.*.error", "\n".join(lines))

    req(out, "# 6. 검색 tool 세 개와 agent 세 개. 검색 경로만 다르고 지시문은 같습니다.")
    for tid, q in (("notes96.manual_search", SEC_RERANK + " | KEEP sid, passage"),
                   ("notes96.manual_search_norerank", SEC_NORERANK + " | KEEP sid, passage"),
                   ("notes96.manual_search_doc", DOC + " | KEEP doc_id, title, body")):
        req(out, f"POST kbn:{S}/api/agent_builder/tools", {
            "id": tid, "type": "esql", "description": TOOL_DESC, "tags": ["notes-96"],
            "configuration": {"query": q, "params": {"q": {"type": "string", "description": PARAM_DESC}}}})
    for aid, tid, name in (("notes96-rag", "notes96.manual_search", "notes96 RAG (section, rerank)"),
                           ("notes96-rag-norerank", "notes96.manual_search_norerank", "notes96 RAG (section, no rerank)"),
                           ("notes96-rag-doc", "notes96.manual_search_doc", "notes96 RAG (whole document)")):
        req(out, f"POST kbn:{S}/api/agent_builder/agents", {
            "id": aid, "name": name, "description": "engineering-notes evaluation agent. Delete after measurements.",
            "labels": ["notes-96"],
            "configuration": {"instructions": INSTRUCTIONS, "tools": [{"tool_ids": [tid]}]}})
    return out


def workflows():
    out = []
    for wid, fname in (("notes-96-rag-eval", "rag-eval.yaml"), ("notes-96-rejudge", "rejudge.yaml"),
                       ("notes-96-rejudge-grounded", "rejudge-grounded.yaml"), ("notes-96-eval-score", "eval-score.yaml"),
                       ("notes-96-eval-nightly", "eval-nightly.yaml")):
        yaml = (HERE / "workflows" / fname).read_text(encoding="utf-8")
        req(out, f"POST kbn:{S}/api/agent_builder/tools/_execute",
            {"tool_id": "platform.workflows.validate_workflow", "tool_params": {"yaml": yaml}})
        req(out, f"POST kbn:{S}/api/workflows/workflow", {"id": wid, "yaml": yaml})
    return out


if __name__ == "__main__":
    (HERE / "setup.console").write_text("\n".join(setup()), encoding="utf-8")
    (HERE / "workflows.console").write_text("\n".join(workflows()), encoding="utf-8")
    print("wrote setup.console, workflows.console")
