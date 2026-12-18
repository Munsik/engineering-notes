**English** · [한국어](README.ko.md)

# Engineering Notes

[Read the notes](https://munsik.github.io/engineering-notes/en/) · [Experiments](https://munsik.github.io/engineering-notes/en/experiments/) · [Tools](https://munsik.github.io/engineering-notes/en/tools/) · [Workshops](https://munsik.github.io/engineering-notes/en/workshops/)

A search result looks right, but the answer leaves out a key fact. Where did it disappear? These notes start with questions like this, explain the design decisions and show what I checked in the lab or in production. They reflect my experience. Consult the official documentation for product behavior.

[Elastic Stack](https://munsik.github.io/engineering-notes/en/elastic/) covers design and operations. [Security](https://munsik.github.io/engineering-notes/en/security/) covers detection across products and [where to place security controls](https://munsik.github.io/engineering-notes/en/security/architecture/). Use the architecture lab to test whether protecting the most important server first is enough. Try the two browser exercises in [detection engineering](https://munsik.github.io/engineering-notes/en/security-detection/) or explore [search and context metrics](https://munsik.github.io/engineering-notes/en/search/12-context-metrics/).

## Elastic Stack series

| Series | What it covers |
|---|---|
| Data design | Shard internals, storage footprint, shards and bulk, data tiers, mappings and field count, metrics (TSDS) |
| Ingest | Choosing a collector, gap-free architectures, UDP syslog, count reconciliation, sizing and running Fleet at scale |
| Search | Query DSL and ES\|QL, Korean analysis (Nori), synonyms, the retrieval layer for semantic search and RAG, LLM context, Agent Builder, Workflows, RAG evaluation, agent traces and context quality |
| Operations | Daily checks, red and yellow health, node failures, full disks, slow clusters, air-gapped checks, the first 30 minutes of an incident |
| Change management | Upgrades, configuration, templates and pipelines, Kibana objects as code, what can and cannot be rolled back |
| Alerting and anomaly detection | Alerting you can trust when it is silent, anomaly detection from job design to daily operation |
| Security and access control | Roles and spaces, document and field level security, audit logs, API keys, security review answers |

[Lab files](labs/) include requests, scripts and results. [Repeated measurements](labs/replay/) document each run, failed attempts and reproduction steps for both editions.

## Preview and check a change

Use Node.js 24 as in CI. Run the first two commands from the repository root. Open <http://localhost:4321/engineering-notes/en/> and stop the server with Ctrl+C before running the remaining checks.

```sh
npm ci
npm run dev
npm run build
npm run check:links
npm run check:seo
npm run check:translations
```

The build writes to `dist/`. The checks cover internal links, anchors, the resource catalog, sitemap, canonical URLs, language links and translations that trail the original. See [search measurement](planning/search-measurement.md) for tracking referrals and citations.

## Write a note

1. Read the [principles](src/content/docs/en/about/principles.md) and [source guidelines](planning/SOURCES.md). Copy [the template](templates/use-case.md) to a collection in `src/content/docs/`. Keep only the sections the topic needs. Mirror the Korean path under `en/`.
2. Keep `draft: true` while writing to exclude a page from deployment. Use Mermaid fences for diagrams. Titles and summaries also appear in JSON-LD and Markdown.
3. In Korean frontmatter, add up to three paths to `related` without language prefixes, extensions or leading or trailing slashes. The site links to the matching language and fills gaps from the series. Remove the draft flag, update the collection index and [roadmap](planning/ROADMAP.md), then run the checks.

## Maintain the resource catalog

[Site areas](src/site-areas.mjs) supply navigation, home cards, RSS and `llms.txt`. Upcoming topics live in `src/site-upcoming.mjs`. The `planning/` directory stays out of the published site.

In [site assets](src/site-assets.mjs), keep IDs stable, provide both titles and descriptions, link the resource and list the default return article first. Use `paths` for problem-based navigation and `changes` for dated publication milestones. The catalog is built with the site. Commits elsewhere do not publish here automatically and the browser needs no GitHub API calls.

## License

Text in `src/content/` uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Lab code and site configuration use [MIT](LICENSE).
