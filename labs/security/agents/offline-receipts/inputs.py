"""Synthetic records only. No reference decisions in the inputs."""


def cases(base, rows):
    return {key: {**base, **change} for key, change in rows.items()}


def inputs():
    return {
        "01": cases(
            dict(employee=True, action="send", grant="send", customer="x", assigned="x",
                 at=4, expires=5, available=True),
            dict(A=dict(grant="summarize"), B={}, C=dict(customer="y"), D=dict(at=5),
                 E=dict(at=5, expires=7), F=dict(grant=None), G=dict(employee=False),
                 H=dict(available=False))),
        "02": cases(
            dict(trusted=True, task="send", action="send", tool="mail", authorized_tool="mail",
                 recipient="x", assigned="x", issuer="requester"),
            dict(A=dict(task="summarize"), B={},
                 C=dict(trusted=False, action="tag", task="tag", tool="isolated",
                        authorized_tool="isolated", recipient="local", assigned="local"),
                 D=dict(recipient="y"), E=dict(tool="bulk"), F=dict(task=None),
                 G=dict(task="summarize"), H=dict(issuer="authorized-order-service"))),
        "03": cases(
            dict(signed=True, action="send", text="v1", approved_text="v1",
                 recipients=["x"], approved_recipients=["x"], tool="single",
                 approved_tool="single", at=4, expires=5, sender=True),
            dict(A={}, B=dict(tool="bulk"), C=dict(recipients=["x", "y"]),
                 D=dict(text="v2"), E=dict(at=5), F=dict(approved_tool=None),
                 G=dict(sender=False), H=dict(sender=None), I=dict(signed=False),
                 J=dict(tool="bulk", approved_tool="bulk"))),
        "04": cases(
            dict(worker=True, delegated=True, action="read", document="x", original=["x"],
                 last=["x"], middle=["x"], revoked=False, at=2, expires=5),
            dict(A={}, B=dict(middle=["y"]), C=dict(middle=None), D=dict(revoked=True),
                 E=dict(at=5), F=dict(delegated=False), G=dict(at=5, expires=7),
                 H=dict(original=["y"]), I=dict(last=["y"]), J=dict(worker=False, middle=None))),
        "05": cases(
            dict(action="confirm", request="q", amount=100, message=True, reply=True,
                 linked=True, readable=True, posted=[["q", 100]], pending=[]),
            dict(A={}, B=dict(posted=[], pending=["q"]), C=dict(posted=[["q", 100], ["q", 100]]),
                 D=dict(message=False, reply=False), E=dict(linked=None), F=dict(readable=False),
                 G={}, H=dict(message=False), I=dict(reply=False), J=dict(posted=[["other", 100]]),
                 K=dict(posted=[["q", 90]]), L=dict(pending=["q"]))),
    }
