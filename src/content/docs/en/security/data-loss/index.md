---
title: Data loss from inside the organization
description: Follow a record from a read through storage, transfer and handling at the destination.
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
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
| [04. Does a successful transfer prove a data leak?](04-receipt-evidence/) | [Separate sender success from receipt, access and onward sharing.](04-receipt-evidence/#decision-26) |
| [05. How should you investigate a transfer during an employee’s notice period?](05-handover/) | [Check the files and recipients against the handover scope regardless of departure dates.](05-handover/#decision-27) |
| [06. Is revoking access enough after a file has been shared?](06-existing-copies/) | [Trace existing copies and onward sharing after closing a link.](06-existing-copies/#decision-33) |

## Common questions

### Where should I look first?

Start with the object ID and version, then match the send request to destination records.
