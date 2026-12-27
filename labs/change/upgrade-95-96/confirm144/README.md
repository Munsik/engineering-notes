# Direct upgrade from 9.5.7 to 9.6.0

[한국어](README.ko.md)

On December 27, 2026, we upgraded two independent, freshly initialized Docker volumes. Each single-node cluster kept its UUID across the restart. The two UUIDs differ. Both versions reported active Basic, one CPU, 1 GiB heap, security and ML off. These synthetic runs follow the [plan](PLAN.md) in 7044287. Keep them separate from the December 14 records and the earlier [fresh 9.6.0 installations](../rerun-local).

| Check | Both runs |
| --- | --- |
| Preflight | The same six deprecation categories were empty before and after the upgrade. The precheck still listed the streams, lookup indices, large pipeline and vector index. |
| Data streams | On the default metrics stream generation 1 stayed on ILM, generation 2 used data stream lifecycle. The explicitly pinned stream stayed on ILM. The unmanaged time series gained a lifecycle, the regular stream did not. |
| Custom policy | The same prefer_ilm=false backing index changed from ILM to data stream lifecycle. Disabling minimum lifecycle restored ILM. Clearing the override returned it to data stream lifecycle. Both attempts to set or clear the new setting on 9.5.7 returned 400. |
| Lookup | Moving the first lookup index to the delete phase on 9.5.7 was acknowledged and later returned 404. Both TTL indices started managed. After upgrade only the regular index remained managed by ILM. Retry and move on the lookup index returned 400. |
| Pipeline | The original ID simulated with the input message visible. The filter hid the output of the set processor. The same oversized body was rejected for both a new ID and a replacement. Of 23 pipelines, 18 had a description. At the 23-pipeline limit a new definition was rejected and updating an existing one succeeded. |
| Vector | The two different source encodings survived. The default fields response changed from a string in an array and a numeric array to two numeric arrays. Both binary responses contained the same Base64 value. |

## Timing boundary

The last successful lookup of the regular index and the first 404 were at 732 and 742 seconds in [run 1](run1/poll.log), 734 and 744 seconds in [run 2](run2/poll.log). The lookup index returned 200 throughout. Times are relative to completion of the 12-minute fixture, including the restart. The poll interval is nominally 10 seconds. These are observations, not the exact deletion times. A final 200 cannot establish indefinite retention.

## Reproduction

Run `python3 -B verify.py` here for offline checks. To repeat, copy the two scripts into an empty sibling directory alongside the original fixture scripts. Use Bash, curl, Python 3 and Docker with the official 9.5.7 and 9.6.0 images already present. Run `bash drive.sh` in the copy, then verify. The driver only uses new local volumes, loopback ports and synthetic inputs. It deletes its own containers and volumes on exit. The fixture scripts issue destructive requests and must never target a shared cluster. The archived requests use response filters. Empty columnar settings output cannot prove the codec or mode. The comparison covers no rolling upgrade, additional nodes, client compatibility beyond this query, Kibana or Hosted deployment.
