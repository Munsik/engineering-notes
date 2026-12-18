import json

from cluster import clock, d, image, net, ready, save, wait


def collect():
    wait(ready)
    rows = []
    node = net + "n1"
    d("cp", "../operations/offline-collect.sh", node + ":/tmp/check.sh")
    for rep in [1, 2]:
        path = "/tmp/offline" + str(rep)
        t = clock()
        status = d(
            "exec",
            "-e",
            "OUT=" + path,
            "-e",
            "ES_URL=http://127.0.0.1:9200",
            node,
            "bash",
            "/tmp/check.sh",
        )
        elapsed = round(clock() - t, 3)
        sizes = d("exec", node, "bash", "-c", "cd " + path + " && wc -c *.txt")
        files = {
            line.split()[1]: int(line.split()[0])
            for line in sizes.splitlines()
            if line.split()[1] != "total"
        }
        oslines = d("exec", node, "cat", path + "/os.txt")
        sections = {
            x.splitlines()[0]: len(x.splitlines()) - 1
            for x in oslines.split("## ")
            if x
        }
        a = {
            "seconds": elapsed,
            "status": status.splitlines()[:-1],
            "bytes": files,
            "os_lines": sections,
        }
        print(
            rep,
            elapsed,
            len(a["status"]),
            sections,
            [x for x in a["status"] if not x.endswith("200")],
        )
        rows.append(a)
        save("offline", rows)


def victim():
    name = net + "victim"
    rows = []
    for rep in (1, 2):
        for kind in ["kill", "oom"]:
            limit = "384m" if kind == "oom" else "1400m"
            d(
                "run",
                "-d",
                "--name",
                name,
                "--network",
                "none",
                "--label",
                "lab=" + net,
                "--memory",
                limit,
                "--memory-swap",
                limit,
                "-e",
                "discovery.type=single-node",
                "-e",
                "xpack.security.enabled=false",
                "-e",
                "xpack.ml.enabled=false",
                "-e",
                "ES_JAVA_OPTS=-Xms512m -Xmx512m -XX:+AlwaysPreTouch -XX:ActiveProcessorCount=2",
                image,
            )

            def state():
                return json.loads(d("inspect", "--format", "{{json .State}}", name))

            try:
                if kind == "kill":
                    wait(lambda: '"started' in d("logs", name), 100, 2)
                    d("kill", "--signal=KILL", name)
                wait(lambda: state()["Status"] == "exited", 90, 1)
                row = {
                    "case": kind,
                    "limit": limit,
                    **{
                        k: v
                        for k, v in state().items()
                        if k
                        in [
                            "OOMKilled",
                            "ExitCode",
                            "Status",
                            "StartedAt",
                            "FinishedAt",
                        ]
                    },
                }
                print(row)
                rows.append(row)
                save("exit", rows)
            finally:
                d("rm", "-f", "-v", name)


if __name__ == "__main__":
    from cluster import verify_lab

    verify_lab()
    collect()
    victim()
