# Kibana Web logs and prebuilt anomaly detection jobs

[한국어](README.ko.md) · 2026-12-20 · [Release comparison](verify.py) · [Trial records and limits](trials.md) · [78 SHA-256](upstream.tsv)

## Which files are included?

Use the [Kibana tutorial](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) to install Web logs in an authorized deployment. Keep a single installation for both runs. The [9.5.5](https://github.com/elastic/kibana/blob/v9.5.5/src/platform/plugins/shared/home/server/services/sample_data/data_sets/logs/index.ts) and [9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/src/platform/plugins/shared/home/server/services/sample_data/data_sets/logs/index.ts) installers read `logs.json.gz`. Both archives had 14,074 lines and SHA-256 `dd68adcdd30ad37da097f62b45436bee1fa3de4557e8e1ea6839956b58d75f55`. A reinstall can shift timestamps even when the archive is unchanged.

- **Change 06.** The [two panels](../../change/dashboards-as-code/dashboards/web-logs-overview.json) reference the installed index. Check index access and space permissions separately.
- **Anomaly Detection 07.** We compared 18 job definitions and their 18 datafeeds per tag. The [controlled comparison](../../controlled/anomaly.py) generates separate inputs. Its scores do not benchmark the shipped jobs.
- **Anomaly Detection 08.** [Our runner](../../replay/hands.py) creates its own job variants. The [first](../../replay/results/web1.json) and [second](../../replay/results/web2.json) runs processed 14,074 documents per job with 1,461 buckets. Advanced, low and population returned 118, 5 and 101 records respectively in both runs. The [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) matrices list anomaly detection under Platinum and Enterprise. Verify the entitlement and ML privileges separately.

## Terms checked

The installer header and [9.5.5](https://github.com/elastic/kibana/blob/v9.5.5/LICENSE.txt) and [9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/LICENSE.txt) repository notices identify a choice between ELv2, AGPLv3-only and SSPL v1 for that source. Follow the header of the specific file. [ELv2](https://www.elastic.co/licensing/elastic-license) includes restrictions on providing a managed service, interfering with license controls and removing notices. See the [examples](https://www.elastic.co/licensing/elastic-license/faq).

We use the sample within Kibana. We found no separate grant to relicense the archive. This repository distributes our instructions, configuration, measurements and [recorded screenshots](../../../planning/reviews/asset-sources.md). It does not bundle Elastic’s sample archive, index export or prebuilt job package. Our [license](../../../LICENSE) does not grant rights to third-party software, data, screens or marks. Keep the original notices and check the relevant terms before redistributing any of those materials.

## Repeat the checks

Run `python3 -B verify.py` here for local records. With `--upstream`, the script also reads 78 tagged public files in memory. It prints SHA-256 for each and compares the two releases. It needs Python 3.10+ and network access only for the optional check.
