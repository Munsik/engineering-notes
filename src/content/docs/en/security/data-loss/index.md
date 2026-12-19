---
title: Data loss from inside the organization
description: Follow a record from a read through storage, transfer and handling at the destination.
translatedFrom: ba283f435be4bda5b73937e2bc78d77bf3ba94f3
sidebar:
  label: Overview
  order: 0
---

Follow a record from a read through storage, transfer and handling at the destination.

## Reading order

| Article | Exercise |
| --- | --- |
| [01. Does permission to read include permission to send?](01-read-vs-send/) | [Separate permission to view, save internally and send outside the organization.](01-read-vs-send/#decision-05) |
| [02. Is watching for large downloads enough?](02-small-exports/) | [Compare the largest download with distinct records sent to one recipient during a day.](02-small-exports/#decision-11) |
| [03. Why block a file that was already approved?](03-changed-file/) | [Compare file contents, recipient and expiry at approval and dispatch.](03-changed-file/#decision-14) |

## Common questions

### Where should I look first?

Start with the object ID and version, then match the send request to destination records.
