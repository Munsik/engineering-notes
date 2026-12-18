from pathlib import Path

from lab import api, docker, net

import dlq
from dlq import idx, perform, save


def drop():
    api("_data_stream/" + idx, method="DELETE")
    docker("volume", "rm", net + "dlq")


def both():
    perform(False)
    settings = api(
        idx
        + "/_settings?flat_settings=true&include_defaults=true&filter_path=*.settings.index*mode,*.settings.*malformed*,*.defaults.*malformed*"
    )
    events = api(
        idx + "/_search?filter_path=hits.hits._ignored,hits.hits._source.message",
        {"size": 8, "_source": ["message"]},
    )
    save("ignored", {"settings": settings, "hits": events["hits"]["hits"]})
    for stage in ("main", "retry1", "retry2"):
        p = dlq.out / ("dlq-" + stage + ".json")
        p.rename(p.with_name("default-" + stage + ".json"))
    drop()
    perform(True)
    drop()


if __name__ == "__main__":
    for n in (1, 2):
        dlq.out = Path("results") / f"dlq-{n}"
        dlq.out.mkdir(parents=True, exist_ok=True)
        both()
