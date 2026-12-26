"""Synthetic string truncation only. No search, inference, or tokenization."""
import json

source = "[base] Apply by Friday.\n[exception] Extensions. Apply by Monday with approval."
required = {"base": "Apply by Friday.", "exception": "Apply by Monday with approval."}
for stage, limit in (("full", len(source)), ("cut", source.index(" Apply by Monday")), ("restore", len(source))):
    sent = source[:limit]
    ids = [key for key in required if f"[{key}]" in sent]
    missing = [key for key, sentence in required.items() if sentence not in sent]
    print(json.dumps(dict(stage=stage, chars=limit, text=sent, ids=ids, missing=missing)))
    assert ids == ["base", "exception"]
    assert missing == (["exception"] if stage == "cut" else [])
