# Could we restore every required record?

[한국어](README.ko.md) · [Plan](PLAN.md)

All eight snapshots succeeded. Only the four that explicitly included the intake stream covered both sources. Even with a complete selection, check the restored orders against the closing ledger.

We ran two fresh local nodes per version. Each restore used the same version as its snapshot. These results cannot establish how long it will take to roll back a production upgrade. The traces also cover the tokenizer comparisons. To verify them offline, run these commands here with Python 3.10 or later.

[Inputs](cases.py) · [Recorder](run.py) · [HTTP traces](raw/README.md)

```sh
python3 -B verify.py --plan
python3 -B verify.py --raw raw
```
