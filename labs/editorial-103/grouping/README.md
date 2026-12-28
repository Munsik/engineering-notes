# Audit grouping with missing IDs

[Input and exact assertions](cases.py) · [First run](run1.ndjson) · [Second run](run2.ndjson) · [Environment and setup](../README.md#repeat)

On December 19, 2026, two new Elasticsearch 9.6.0 trial nodes received synthetic documents with explicit keyword mappings. No login or permission changes were made. These queries isolate grouping and filtering. They do not test event production, timestamps, collection, the ECH pipeline or whether a marker proves an identity.

| Lines | Observations reproduced in each run |
| --- | --- |
| 5–15, 21–22 | The same 11 failure events split into groups of 6 and 5 by address. Only the user-level group exceeded ten. The fixture supplied a marker on eight events. |
| 16–20, 23–24 | The change and grant with the same ID gave one valid pair. Two unrelated records without IDs also appeared as a pair until we excluded null IDs. Retain the unpaired source records for separate review. |

Run `python3 -B verify.py` here to check both captures. To repeat, use `python3 -B fresh.py grouping "$work/grouping"` from the parent directory after completing setup there.
