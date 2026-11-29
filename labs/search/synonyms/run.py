"""05. Synonyms API와 Nori 조합 실측 스크립트(단일 노드, analysis-nori 플러그인 필요).

  python3 run.py --exp A   # decompound_mode별로 synonym rule이 적용되는지(mixed 함정)
  python3 run.py --exp B   # rule 하나를 PUT하면 재색인 없이 검색 결과가 바뀌는지
  python3 run.py --exp C   # lenient: false에서 처리할 수 없는 rule을 PUT하면(저장, reload 실패, 재오픈 시 RED)
  python3 run.py --exp D   # lenient: true(기본)에서 같은 rule을 PUT하면(조용히 무시)
  python3 run.py --exp E   # 검증용 index와 검증용 set으로 rule을 먼저 걸러 내는 절차
  python3 run.py --exp F   # 9.5: filter 하나에 synonym set 여러 개, refresh=false 후 한 번에 reload
  python3 run.py --exp G   # synonyms_set을 index analyzer에 쓰면
  python3 run.py --exp H   # rule 추가 직후 request cache, _validate/query explain, 품사 필터가 단어 가운데를 지우는 rule
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import es, drop, bulk_load, save, tokens
import catalog

HERE = os.path.dirname(os.path.abspath(__file__))


def put_set(name, rules):
    _, r = es("PUT", f"/_synonyms/{name}", {"synonyms_set": [{"id": k, "synonyms": v} for k, v in rules.items()]})
    return r


def syn_index(name, sets, mode="discard", lenient=None, pos=True, rules_dict=None):
    tok = {"type": "nori_tokenizer", "decompound_mode": mode}
    if rules_dict:
        tok["user_dictionary_rules"] = rules_dict
    syn = {"type": "synonym_graph", "synonyms_set": sets, "updateable": True}
    if lenient is not None:
        syn["lenient"] = lenient
    pre = (["ko_pos"] if pos else []) + ["nori_readingform", "lowercase"]
    drop(name)
    code, r = es("PUT", f"/{name}?wait_for_active_shards=1&timeout=10s", {
        "settings": {"number_of_shards": 1, "number_of_replicas": 0, "analysis": {
            "tokenizer": {"ko_tok": tok},
            "filter": {"ko_pos": {"type": "nori_part_of_speech"}, "ko_syn": syn},
            "analyzer": {"ko_index": {"tokenizer": "ko_tok", "filter": pre},
                         "ko_search": {"tokenizer": "ko_tok", "filter": pre + ["ko_syn"]}}}},
        "mappings": {"properties": {"title": {"type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search"}}}},
        ok=None)
    return code, r


def health(name):
    _, r = es("GET", f"/_cluster/health/{name}?timeout=5s", ok=None)
    return r.get("status")


def count(name, q):
    _, r = es("POST", f"/{name}/_count", {"query": {"match": {"title": q}}}, ok=None)
    return r.get("count", r.get("error", {}).get("type") if isinstance(r, dict) else r)


def exp_a():
    put_set("lab-syn-a", {"r1": "노트북, 랩탑", "r2": "휴대폰, 핸드폰, 스마트폰", "r3": "무선이어폰, 블루투스이어폰",
                          "r4": "세종시, 세종특별자치시", "r5": "갤럭시, galaxy"})
    res = {}
    for mode in ("discard", "mixed", "none"):
        name = f"lab-syn-{mode}"
        syn_index(name, "lab-syn-a", mode=mode)
        res[mode] = {q: tokens(name, analyzer="ko_search", text=q) for q in ("노트북", "핸드폰", "무선이어폰", "갤럭시")}
    code, r = syn_index("lab-syn-mixed-strict", "lab-syn-a", mode="mixed", lenient=False)
    time.sleep(2)
    res["mixed_lenient_false"] = {"create_status": code, "shards_acknowledged": r.get("shards_acknowledged"),
                                  "health": health("lab-syn-mixed-strict")}
    drop("lab-syn-mixed-strict")
    save(HERE, "exp_a.json", res)


def exp_b():
    put_set("lab-syn-b", {"r1": "노트북, 랩탑"})
    name = "lab-syn-live"
    syn_index(name, "lab-syn-b")
    bulk_load(name, iter([{"title": "가벼운 랩탑 추천"}, {"title": "갤럭시 S26 사전예약 혜택"}, {"title": "블루투스이어폰 할인"}]))
    res = {"before": {q: count(name, q) for q in ("노트북", "galaxy", "무선이어폰")}}
    t0 = time.time()
    _, r = es("PUT", "/_synonyms/lab-syn-b/r2", {"synonyms": "갤럭시, galaxy"})
    res["put_rule_ms"] = round((time.time() - t0) * 1000)
    res["put_rule_response"] = r
    res["after"] = {q: count(name, q) for q in ("노트북", "galaxy", "무선이어폰")}
    save(HERE, "exp_b.json", res)


def exp_c():
    put_set("lab-syn-c", {"r1": "노트북, 랩탑"})
    name = "lab-syn-strict"
    syn_index(name, "lab-syn-c", lenient=False)
    bulk_load(name, iter([{"title": "가벼운 랩탑 추천"}]))
    res = {"1_health": health(name), "1_search_노트북": count(name, "노트북")}
    _, r = es("PUT", "/_synonyms/lab-syn-c/r2", {"synonyms": "그리고, 그러나"}, ok=None)
    res["2_put_bad_rule_response"] = r
    _, s = es("GET", "/_synonyms/lab-syn-c")
    res["2_set_after_put"] = s
    res["2_search_노트북(이전 analyzer로 계속 동작)"] = count(name, "노트북")
    es("POST", f"/{name}/_close")
    es("POST", f"/{name}/_open?wait_for_active_shards=0", ok=None)
    time.sleep(3)
    res["3_health_after_reopen"] = health(name)
    res["3_search_after_reopen"] = count(name, "노트북")
    es("DELETE", "/_synonyms/lab-syn-c/r2")
    time.sleep(2)
    res["4_health_after_rule_delete"] = health(name)
    es("POST", f"/{name}/_close")
    es("POST", f"/{name}/_open?wait_for_active_shards=1")
    time.sleep(2)
    res["5_health_after_close_open"] = health(name)
    res["5_search"] = count(name, "노트북")
    save(HERE, "exp_c.json", res)


def exp_d():
    put_set("lab-syn-d", {"r1": "노트북, 랩탑"})
    name = "lab-syn-lenient"
    syn_index(name, "lab-syn-d")
    bulk_load(name, iter([{"title": "가벼운 랩탑 추천"}, {"title": "블루투스이어폰 할인"}]))
    _, r1 = es("PUT", "/_synonyms/lab-syn-d/r2", {"synonyms": "그리고, 그러나"})
    _, r2 = es("PUT", "/_synonyms/lab-syn-d/r3", {"synonyms": "무선이어폰, 블루투스이어폰"})
    es("POST", f"/{name}/_close")
    es("POST", f"/{name}/_open?wait_for_active_shards=1")
    time.sleep(2)
    res = {"put_bad_rule_failures": r1["reload_analyzers_details"]["_shards"]["failed"],
           "put_good_rule_failures": r2["reload_analyzers_details"]["_shards"]["failed"],
           "health_after_reopen": health(name),
           "search_노트북": count(name, "노트북"), "search_무선이어폰": count(name, "무선이어폰"),
           "tokens_그리고": tokens(name, analyzer="ko_search", text="그리고")}
    save(HERE, "exp_d.json", res)


def validate(rule_id, rule, val_set="lab-syn-validate", val_index="lab-syn-validator"):
    """운영 set에 넣기 전에 검증용 set에서 reload 실패 여부를 본다. 실패하든 성공하든 검증용 rule은 지운다."""
    _, r = es("PUT", f"/_synonyms/{val_set}/{rule_id}", {"synonyms": rule}, ok=None)
    failures = [f for f in r.get("reload_analyzers_details", {}).get("_shards", {}).get("failures", [])
                if f.get("index") == val_index]
    es("DELETE", f"/_synonyms/{val_set}/{rule_id}", ok=None)
    if failures:
        reason = failures[0]["reason"]
        while "caused_by" in reason:
            reason = reason["caused_by"]
        return False, reason.get("reason")
    return True, None


def exp_e():
    put_set("lab-syn-validate", {"seed": "노트북, 랩탑"})
    syn_index("lab-syn-validator", "lab-syn-validate", lenient=False)
    put_set("lab-syn-prod", {"r1": "노트북, 랩탑"})
    syn_index("lab-syn-prod-index", "lab-syn-prod")
    candidates = {"r2": "갤럭시, galaxy", "r3": "그리고, 그러나", "r4": "무선이어폰, 블루투스이어폰", "r5": "의, 에서"}
    res = {}
    for rid, rule in candidates.items():
        ok, why = validate(rid, rule)
        res[rid] = {"rule": rule, "valid": ok, "reason": why}
        if ok:
            es("PUT", f"/_synonyms/lab-syn-prod/{rid}", {"synonyms": rule})
    _, s = es("GET", "/_synonyms/lab-syn-prod")
    res["prod_set_after"] = [x["synonyms"] for x in s["synonyms_set"]]
    res["validator_health"] = health("lab-syn-validator")
    save(HERE, "exp_e.json", res)


def exp_f():
    put_set("lab-syn-domain", {"d1": "노트북, 랩탑"})
    put_set("lab-syn-brand", {"b1": "갤럭시, galaxy"})
    name = "lab-syn-multi"
    code, r = syn_index(name, ["lab-syn-domain", "lab-syn-brand"])
    res = {"create": code, "노트북": tokens(name, analyzer="ko_search", text="노트북"),
           "갤럭시": tokens(name, analyzer="ko_search", text="갤럭시")}
    t0 = time.time()
    for i in range(20):
        es("PUT", f"/_synonyms/lab-syn-brand/x{i}?refresh=false", {"synonyms": f"모델{i}, model{i}"})
    res["20_rules_refresh_false_ms"] = round((time.time() - t0) * 1000)
    res["before_reload_모델3"] = tokens(name, analyzer="ko_search", text="모델3")
    _, rr = es("POST", f"/{name}/_reload_search_analyzers")
    res["reload_response"] = rr
    res["after_reload_모델3"] = tokens(name, analyzer="ko_search", text="모델3")
    t0 = time.time()
    for i in range(20, 40):
        es("PUT", f"/_synonyms/lab-syn-brand/x{i}", {"synonyms": f"모델{i}, model{i}"})
    res["20_rules_refresh_true_ms"] = round((time.time() - t0) * 1000)
    save(HERE, "exp_f.json", res)


def exp_g():
    put_set("lab-syn-g", {"r1": "노트북, 랩탑"})
    drop("lab-syn-indextime")
    code, r = es("PUT", "/lab-syn-indextime", {"settings": {"analysis": {
        "filter": {"s": {"type": "synonym_graph", "synonyms_set": "lab-syn-g", "updateable": True}},
        "analyzer": {"a": {"tokenizer": "nori_tokenizer", "filter": ["s"]}}}},
        "mappings": {"properties": {"title": {"type": "text", "analyzer": "a"}}}}, ok=None)
    res = {"status": code, "error": (r.get("error") or {}).get("reason") if isinstance(r, dict) else r}
    drop("lab-syn-indextime")
    save(HERE, "exp_g.json", res)


def exp_h():
    """rule을 추가한 직후 같은 _count 요청이 옛 결과를 돌려주는지, explain에 synonym이 어떻게 보이는지 확인한다."""
    s_, live, val, vset = "lab-syn-h", "lab-syn-h-live", "lab-syn-h-validator", "lab-syn-h-validate"
    put_set(s_, {"r1": "노트북, 랩탑"})
    syn_index(live, s_)
    bulk_load(live, iter([{"title": "가벼운 랩탑 추천"}, {"title": "갤럭시 S26 사전예약 혜택"}, {"title": "블루투스이어폰 할인"}]))

    def cnt():
        _, r = es("POST", f"/{live}/_count", {"query": {"match": {"title": "galaxy"}}})
        return r["count"]

    def rc():
        _, r = es("GET", f"/{live}/_stats/request_cache")
        return r["_all"]["primaries"]["request_cache"]
    res = {"before_count": cnt(), "before_count_again": cnt(), "rc_before": rc()}
    _, r = es("PUT", f"/_synonyms/{s_}/r2", {"synonyms": "갤럭시, galaxy"})
    res["put"] = r["result"]
    res["after_count"] = cnt()
    _, r = es("POST", f"/{live}/_search", {"size": 10, "query": {"match": {"title": "galaxy"}}})
    res["after_search_size10"] = r["hits"]["total"]["value"]
    res["rc_after"] = rc()
    es("POST", f"/{live}/_cache/clear?request=true")
    res["after_clear_count"] = cnt()
    es("PUT", f"/_synonyms/{s_}/r3", {"synonyms": "겔럭시 => 갤럭시"})
    for q in ("galaxy", "겔럭시"):
        _, r = es("POST", f"/{live}/_validate/query?explain=true", {"query": {"match": {"title": q}}})
        res[f"explain_{q}"] = r["explanations"][0]["explanation"]
    put_set(vset, {"seed": "노트북, 랩탑"})
    code, _ = syn_index(val, vset, lenient=False)
    res["validator_create"] = code
    ok, why = validate("r9", "검증용규칙, 시험규칙", val_set=vset, val_index=val)
    res["mid_removed"] = {"valid": ok, "reason": why}
    _, r = es("POST", "/_analyze", {"tokenizer": "nori_tokenizer", "filter": ["nori_part_of_speech"], "text": "검증용규칙"})
    res["tokens_검증용규칙"] = [[t["token"], t["position"]] for t in r["tokens"]]
    drop(live, val)
    save(HERE, "exp_h.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    globals()["exp_" + ap.parse_args().exp.lower()]()
