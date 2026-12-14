"""raw_run1.jsonl, raw_run2.jsonl에서 본문 표용 CSV 두 개를 만든다.

  python3 summarize.py results/9.6.0

summary.csv는 칸마다 "1회차 / 2회차", disk_usage_run2.csv는 2회차 _disk_usage 구조별 합계(MB)다.
"""
import json, sys, csv
d = sys.argv[1]
def load(p):
    return [json.loads(l) for l in open(p)]
r1, r2 = load(f"{d}/raw_run1.jsonl"), load(f"{d}/raw_run2.jsonl")
k = lambda r: (r["dataset"], r["config"])
m1 = {k(r): r for r in r1}; m2 = {k(r): r for r in r2}
std2 = {r["dataset"]: r for r in r2 if r["config"] == "std"}
std1 = {r["dataset"]: r for r in r1 if r["config"] == "std"}
w = csv.writer(open(f"{d}/summary.csv", "w"))
w.writerow("dataset,config,docs,mb_after_fm,bytes_per_doc,reduction_vs_std,before_fm_mb,docs_per_sec,cpu_ms_per_1k,term,agg,fetch,match".split(","))
for r in r2:
    a, b = m1[k(r)], r
    f = lambda x: f"{x:.1f}"
    red = lambda rr, s: f"{round((1 - rr['store_after_fm']/s['store_after_fm'])*100)}%"
    w.writerow([b["dataset"], b["config"], b["docs"],
        f"{f(a['store_after_fm']/1e6)} / {f(b['store_after_fm']/1e6)}",
        f"{a['bytes_per_doc_after_fm']} / {b['bytes_per_doc_after_fm']}",
        f"{red(a, std1[a['dataset']])} / {red(b, std2[b['dataset']])}",
        f"{f(a['store_before_fm']/1e6)} / {f(b['store_before_fm']/1e6)}",
        f"{a['docs_per_sec']} / {b['docs_per_sec']}",
        f"{a['es_cpu_ms_per_1k_docs']} / {b['es_cpu_ms_per_1k_docs']}",
        *[f"{a['query_ms'][q]} / {b['query_ms'][q]}" for q in ["term_count","range_terms_agg","fetch_100_source","match_message"]]])
w2 = csv.writer(open(f"{d}/disk_usage_run2.csv", "w"))
w2.writerow("dataset,config,total_mb,inverted_index_mb,stored_fields_mb,doc_values_mb,points_mb,norms_mb,top3".split(","))
for r in r2:
    du = r["disk_usage"]; bs = du["by_structure"]
    mb = lambda x: f"{x/1e6:.1f}"
    w2.writerow([r["dataset"], r["config"], mb(du["store_size_in_bytes"]), mb(bs["inverted_index"]), mb(bs["stored_fields"]),
                 mb(bs["doc_values"]), mb(bs["points"]), mb(bs["norms"]), ", ".join(f"{n}:{v/1e6:.1f}" for n, v in du["top_fields"][:4])])
