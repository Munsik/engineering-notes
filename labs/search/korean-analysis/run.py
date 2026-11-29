"""04. 한국어 분석기(Nori) 실측 스크립트(단일 노드, analysis-nori 플러그인 필요).

  python3 run.py --exp A   # 같은 문장을 standard, nori, decompound_mode 세 가지로 분석
  python3 run.py --exp B   # 기본 stoptags의 XPN: 비급여가 급여가 되는 문제와 두 가지 해결
  python3 run.py --exp C   # 카탈로그 10만 건: discard, mixed, none, standard의 크기와 검색 결과
  python3 run.py --exp D   # 사용자 사전을 바꾸면 기존 문서가 검색되지 않는 문제와 _update_by_query
  python3 run.py --exp E   # ES|QL에서 nori 필드: == 대 MATCH
  python3 run.py --exp F   # nori_number, nori_readingform
  python3 run.py --exp G   # index analyzer와 search analyzer의 decompound_mode 조합(C의 lab-cat-mixed 사용)
  python3 run.py --exp H   # discard에서 복합명사 검색을 좁히는 operator와 minimum_should_match, 사용자 사전의 비정상
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import es, drop, bulk_load, save, tokens
import catalog

HERE = os.path.dirname(os.path.abspath(__file__))


def ko_index(name, mode="discard", rules=None, pos=True, extra=None, field="title"):
    tok = {"type": "nori_tokenizer", "decompound_mode": mode}
    if rules is not None:
        tok["user_dictionary_rules"] = rules
    filters = (["ko_pos"] if pos else []) + ["nori_readingform", "lowercase"]
    body = {"settings": {"number_of_shards": 1, "number_of_replicas": 0,
                         "analysis": {"tokenizer": {"ko_tok": tok},
                                      "filter": {"ko_pos": {"type": "nori_part_of_speech"}},
                                      "analyzer": {"ko": {"tokenizer": "ko_tok", "filter": filters}}}},
            "mappings": {"properties": {field: {"type": "text", "analyzer": "ko"}}}}
    if extra:
        body["mappings"]["properties"].update(extra)
    drop(name)
    es("PUT", f"/{name}", body)


SAMPLES = ["엘라스틱서치를 도입한 은행", "무선이어폰 사전예약 혜택", "로봇청소기와 공기청정기를 같이 샀어요",
           "삼성전자 갤럭시 휴대폰케이스", "가곡역 근처 맛집", "세종시청 민원실"]


def exp_a():
    res = {}
    for mode in ("discard", "mixed", "none"):
        ko_index(f"lab-ko-{mode}", mode=mode, pos=False)
    for s in SAMPLES:
        res[s] = {
            "standard": tokens(None, analyzer="standard", text=s),
            "nori(기본 analyzer)": tokens(None, analyzer="nori", text=s),
            **{f"nori_tokenizer {m}": tokens(f"lab-ko-{m}", analyzer="ko", text=s) for m in ("discard", "mixed", "none")},
        }
    save(HERE, "exp_a.json", res)


def exp_b():
    res = {"nori 기본": tokens(None, analyzer="nori", text="비급여 항목 안내")}
    ko_index("lab-ko-xpn-dict", rules=["비급여"])
    res["user_dictionary_rules에 비급여"] = tokens("lab-ko-xpn-dict", analyzer="ko", text="비급여 항목 안내")
    # 문서에 적힌 기본 목록(E*, J* 계열이 빠져 있음)을 그대로 복사하고 XPN만 뺀 경우
    doc_list = ["IC", "MAG", "MAJ", "MM", "SP", "SSC", "SSO", "SC", "SE", "XSA", "XSN", "XSV", "UNA", "NA", "VSV"]
    # Lucene KoreanPartOfSpeechStopFilter.DEFAULT_STOP_TAGS에서 XPN만 뺀 목록
    lucene_list = ["EP", "EF", "EC", "ETN", "ETM", "IC", "JKS", "JKC", "JKG", "JKO", "JKB", "JKV", "JKQ", "JX", "JC",
                   "MAG", "MAJ", "MM", "SP", "SSC", "SSO", "SC", "SE", "XSA", "XSN", "XSV", "UNA", "NA", "VSV"]
    drop("lab-ko-xpn-stop")
    es("PUT", "/lab-ko-xpn-stop", {"settings": {"analysis": {
        "filter": {"doc_no_xpn": {"type": "nori_part_of_speech", "stoptags": doc_list},
                   "lucene_no_xpn": {"type": "nori_part_of_speech", "stoptags": lucene_list}},
        "analyzer": {"doc": {"tokenizer": "nori_tokenizer", "filter": ["doc_no_xpn", "lowercase"]},
                     "lucene": {"tokenizer": "nori_tokenizer", "filter": ["lucene_no_xpn", "lowercase"]}}}}})
    for s_ in ("비급여 항목 안내", "비정상 종료와 재시작"):
        res[f"nori 기본: {s_}"] = tokens(None, analyzer="nori", text=s_)
        res[f"문서 목록에서 XPN 제외: {s_}"] = tokens("lab-ko-xpn-stop", analyzer="doc", text=s_)
        res[f"Lucene 기본 목록에서 XPN 제외: {s_}"] = tokens("lab-ko-xpn-stop", analyzer="lucene", text=s_)
    save(HERE, "exp_b.json", res)


def exp_c():
    n = 100000
    docs = list(catalog.gen(n))
    names = {}
    for mode in ("discard", "mixed", "none"):
        name = f"lab-cat-{mode}"
        ko_index(name, mode=mode, extra={"description": {"type": "text", "analyzer": "ko"}})
        names[mode] = name
    drop("lab-cat-standard")
    es("PUT", "/lab-cat-standard", {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                                    "mappings": {"properties": {"title": {"type": "text"}, "description": {"type": "text"}}}})
    names["standard"] = "lab-cat-standard"
    for name in names.values():
        bulk_load(name, iter(docs))
        es("POST", f"/{name}/_forcemerge?max_num_segments=1")
    queries = ["이어폰", "무선이어폰", "무선 이어폰", "청소기", "로봇청소기", "마우스", "게이밍마우스", "케이스", "휴대폰"]
    res = {"size": {}, "match": {}, "match_phrase": {}}
    for mode, name in names.items():
        _, du = es("POST", f"/{name}/_disk_usage?run_expensive_tasks=true")
        res["size"][mode] = {f: du[name]["fields"][f]["inverted_index"]["total_in_bytes"] for f in ("title", "description")}
        for q in queries:
            for kind in ("match", "match_phrase"):
                _, r = es("POST", f"/{name}/_count", {"query": {kind: {"title": q}}})
                res[kind].setdefault(q, {})[mode] = r["count"]
    res["truth_by_category"] = {}
    for q in queries:
        res["truth_by_category"][q] = sum(1 for d in docs if q.replace(" ", "") in d["category"])
    save(HERE, "exp_c.json", res)


def exp_d():
    idx = "lab-ko-dict"
    ko_index(idx, rules=[], pos=False)
    es("POST", f"/{idx}/_doc?refresh=true", {"title": "오픈서치에서 이관한 사례"})
    def phrase():
        _, r = es("POST", f"/{idx}/_count", {"query": {"match_phrase": {"title": "오픈서치"}}})
        return r["count"]
    res = {"1_before_tokens": tokens(idx, field="title", text="오픈서치에서"), "1_before_phrase_hits": phrase()}
    code, r = es("PUT", f"/{idx}/_settings", {"index": {"analysis": {"tokenizer": {"ko_tok": {
        "type": "nori_tokenizer", "decompound_mode": "discard", "user_dictionary_rules": ["오픈서치"]}}}}}, ok=None)
    res["2_update_on_open_index"] = {"status": code, "error": r.get("error", {}).get("type")}
    es("POST", f"/{idx}/_close")
    es("PUT", f"/{idx}/_settings", {"index": {"analysis": {"tokenizer": {"ko_tok": {
        "type": "nori_tokenizer", "decompound_mode": "discard", "user_dictionary_rules": ["오픈서치"]}}}}})
    es("POST", f"/{idx}/_open?wait_for_active_shards=1")
    time.sleep(1)
    res["3_after_tokens"] = tokens(idx, field="title", text="오픈서치에서")
    res["3_after_phrase_hits(재색인 전)"] = phrase()
    _, u = es("POST", f"/{idx}/_update_by_query?refresh=true")
    res["4_update_by_query_updated"] = u["updated"]
    res["4_after_ubq_phrase_hits"] = phrase()
    save(HERE, "exp_d.json", res)


def exp_e():
    idx = "lab-cat-discard"
    def q(s):
        _, r = es("POST", "/_query", {"query": s})
        return r["values"][0][0]
    res = {
        "title == 로봇청소기": q(f'FROM {idx} | WHERE title == "로봇청소기" | STATS c = COUNT(*)'),
        "title LIKE *로봇청소기*": q(f'FROM {idx} | WHERE title LIKE "*로봇청소기*" | STATS c = COUNT(*)'),
        "MATCH(title, 로봇청소기)": q(f'FROM {idx} | WHERE MATCH(title, "로봇청소기") | STATS c = COUNT(*)'),
        "MATCH_PHRASE(title, 로봇청소기)": q(f'FROM {idx} | WHERE MATCH_PHRASE(title, "로봇청소기") | STATS c = COUNT(*)'),
        "title : 청소기": q(f'FROM {idx} | WHERE title : "청소기" | STATS c = COUNT(*)'),
    }
    save(HERE, "exp_e.json", res)


def exp_f():
    drop("lab-ko-num")
    es("PUT", "/lab-ko-num", {"settings": {"analysis": {
        "tokenizer": {"t": {"type": "nori_tokenizer", "discard_punctuation": "false"}},
        "filter": {"sp": {"type": "nori_part_of_speech", "stoptags": ["SP"]}},
        "analyzer": {"num": {"tokenizer": "t", "filter": ["sp", "nori_number"]},
                     "hanja": {"tokenizer": "nori_tokenizer", "filter": ["nori_readingform"]}}}}})
    res = {
        "nori_number: 삼천이백원 할인": tokens("lab-ko-num", analyzer="num", text="삼천이백원 할인"),
        "nori_number: ３.２천 개": tokens("lab-ko-num", analyzer="num", text="３.２천 개"),
        "nori_readingform: 鄕歌 연구": tokens("lab-ko-num", analyzer="hanja", text="鄕歌 연구"),
    }
    save(HERE, "exp_f.json", res)


def exp_g():
    """색인은 mixed, 검색은 discard 또는 none으로 나눴을 때의 결과."""
    combos = {"index_mixed_search_discard": "discard", "index_mixed_search_none": "none"}
    queries = ["휴대폰", "폰", "청소기", "로봇청소기", "무선 이어폰", "휴대폰케이스"]
    res = {}
    for name, smode in combos.items():
        drop(name)
        es("PUT", f"/{name}", {"settings": {"number_of_shards": 1, "number_of_replicas": 0, "analysis": {
            "tokenizer": {"t_idx": {"type": "nori_tokenizer", "decompound_mode": "mixed"},
                          "t_srch": {"type": "nori_tokenizer", "decompound_mode": smode}},
            "filter": {"ko_pos": {"type": "nori_part_of_speech"}},
            "analyzer": {"ko_index": {"tokenizer": "t_idx", "filter": ["ko_pos", "nori_readingform", "lowercase"]},
                         "ko_search": {"tokenizer": "t_srch", "filter": ["ko_pos", "nori_readingform", "lowercase"]}}}},
            "mappings": {"properties": {"title": {"type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search"}}}})
        es("POST", "/_reindex?refresh=true", {"source": {"index": "lab-cat-mixed", "_source": ["title"]}, "dest": {"index": name}})
        for q in queries:
            row = {}
            for kind in ("match", "match_phrase"):
                _, r = es("POST", f"/{name}/_count", {"query": {kind: {"title": q}}})
                row[kind] = r["count"]
            res.setdefault(q, {})[name] = row
    for q in queries:
        for mode in ("discard", "mixed", "none"):
            row = {}
            for kind in ("match", "match_phrase"):
                _, r = es("POST", f"/lab-cat-{mode}/_count", {"query": {kind: {"title": q}}})
                row[kind] = r["count"]
            res[q][f"same_{mode}"] = row
    save(HERE, "exp_g.json", res)


def exp_h():
    """discard가 휴대폰을 휴대, 폰으로 나눠 스마트폰까지 찾는 문제를 query 옵션으로 좁힌다."""
    idx = "lab-ko-and"
    ko_index(idx)
    docs = []
    for i in range(50):
        docs.append({"title": f"한빛전자 방수 휴대폰케이스 X-{i} 블랙"})
        docs.append({"title": f"누리텍 고속충전 스마트폰 Pro-{i} 화이트"})
    bulk_load(idx, iter(docs))

    def cnt(q):
        _, r = es("POST", f"/{idx}/_count", {"query": q})
        return r["count"]
    res = {"docs": {"휴대폰케이스": 50, "스마트폰": 50},
           "match_or": cnt({"match": {"title": "휴대폰"}}),
           "match_and": cnt({"match": {"title": {"query": "휴대폰", "operator": "and"}}}),
           "msm100": cnt({"match": {"title": {"query": "휴대폰", "minimum_should_match": "100%"}}}),
           "phrase": cnt({"match_phrase": {"title": "휴대폰"}})}
    _, r = es("POST", "/_analyze", {"tokenizer": {"type": "nori_tokenizer", "user_dictionary_rules": ["비정상"]},
                                    "filter": ["nori_part_of_speech", "nori_readingform", "lowercase"], "text": "비정상 종료와 재시작"})
    res["user_dictionary_비정상"] = [t["token"] for t in r["tokens"]]
    drop(idx)
    save(HERE, "exp_h.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    globals()["exp_" + ap.parse_args().exp.lower()]()
