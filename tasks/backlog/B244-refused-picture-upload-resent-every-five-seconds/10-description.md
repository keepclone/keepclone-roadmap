# Stop a picture the server keeps refusing from using mobile data every five seconds

# Abstract

When the server, or a proxy in front of it, refuses a picture upload
with an answer the app cannot act on, the app sends the whole picture
again at the next transfer pass. Passes run every five seconds while
the app is open, and nothing makes them wait longer after such a
refusal. On mobile data, a misconfigured server costs the person the
picture's size every five seconds for as long as the app is in front.

Example: an operator puts the server behind a proxy that answers every
`PUT` with a 307 redirect, or that has a body limit below the server's.
A person attaches a 4.4 MB photo and leaves the app open on the note
list for ten minutes. On a link fast enough to send it within 5 s,
the phone sends about 120 copies, around 530 MB, and every one is
refused. On a slower link it sends without a pause. With three such
photos the pass goes on to the next upload after each refusal, so it
sends all three each time.

# Context

Found in `F157`'s device checks (its `50-result.md`, "Noticed", and
`40-log.md`). Against a probe answering the upload with 307, then 301,
the picture went out again at every 5 s pass: 4.4 MB per 5 s. The core's
own sender does the same, so `F156`'s shell mover did not introduce it:
both read an upload's answer through the same `record_upload`.

What the tree says (main `53de9053`):

```yaml
cadence:
  core/crates/keepclone-core/src/application/sync.rs:30:
    INTERVAL_MILLIS = 5_000, "a pass is due this long after the last
    one of its kind"
  sync.rs:493-512 schedule_over:
    next_transfer_at = last_transfer_at + 5 s, whatever the last
    transfer's ending was; none while one is in flight, so a pass
    longer than 5 s is followed at once by the next
  sync.rs:530-539 passes_run:
    passes run only in the foreground (ADR-0021)
how an upload's answer is read:
  core/crates/keepclone-sync/src/http.rs:254-285 blob_answer:
    2xx, 404, 410, the server's own 413, 507, 429 and 5xx are read;
    every other status falls to BlobExchange::Refused
  core/crates/keepclone-sync/src/http/native.rs:115-134:
    the core follows no redirect, so a 3xx is an answer, and Refused
  core/crates/keepclone-sync/src/transfer.rs:897-961 record_upload:
    Refused -> the address goes in `rejected`; the row stays pending
    and the pass goes on to the next upload
  sync.rs:300-316 record_transfer, its doc comment:
    "the row stays owed and is sent, and refused, again on every
    pass. A proxy's 413 is one"
```

Which upload answers end the resending and which do not:

| Answer | What happens to the picture | Wait before the next send |
|---|---|---|
| 2xx | stored | none needed |
| the server's 413 `blob_too_large` | marked too large, never sent again | for good |
| 410 | remembered deleted | for good |
| 507 | account full; no upload until a storage read shows room | until room |
| 3xx, 400, 403, a proxy's 413, any other unread status | `rejected`, sent again; the pass goes on to the next upload | **none: next pass, 5 s** |
| 429, 5xx, unreachable, body lost after headers | sent again; the pass sends no other upload | **none: next pass, 5 s** |

Downloads already wait. A download's 404 starts a wait that doubles from
two seconds to four minutes, and a stalled body puts the address off for
four minutes doubling to an hour (`core/doc/architecture/attachments.md`,
"What each answer to an upload does" and the paragraph after it).
Uploads have no such wait. No `Retry-After` header is read anywhere in
the core.

Why it was built this way: `B234` made a proxy's 413 leave the picture
owed rather than marked too large, so that it goes up once the operator
fixes the proxy. That must stay true. The cost of sending it every pass
was not weighed there. `B236` (backlog) gives a push the same reading of
a proxy's 413, so edits would be resent every pass too; a push is
usually small, but one a proxy refuses as too large is not.

Google Keep, the reference: its server is Google's and is not
misconfigured by an operator, so this case does not arise for it.
Android's own job scheduler, WorkManager, backs a failed job off
exponentially by default, from 30 s; that is the platform's convention
for a retry that keeps failing.

The cadence and the status the person sees are ADR-0032's ("Trying
again shortly." with the picture under "Pictures waiting to go out", as
`F157` saw). `B211` and `B214` (backlog) are about what that status says
on a slow link; they do not change how often a picture is sent.

# Open questions

1. **What the wait is.** The maintainer decides.

   | Option | What the person gets | For | Against |
   |---|---|---|---|
   | a. A wait per picture that doubles after each refusal, up to a cap (as downloads do) | Data spent falls off fast; a fixed proxy is picked up within the cap | Same shape as the download waits; no new control | A fixed server waits up to the cap unless something clears the wait |
   | b. No further send of that picture until something changes: the person taps "Sync now", the app restarts, or the server address changes | Nothing spent after the first refusal | Least data | A fixed proxy is not noticed until the person acts; the screen must say so |
   | c. (a), and "Sync now" clears the wait | As (a), with a way to retry at once | Keeps a person in control after fixing the server | One more rule in the schedule |

2. **Which answers get the wait.** Only the `rejected` class (a refusal
   the app cannot act on), or also 429, 5xx and an unreachable upload?
   Those also resend the whole body every 5 s, one picture per pass. A
   429 or 503 may carry `Retry-After`, which nothing reads today.

3. **What the sync screen says during the wait.** "Trying again
   shortly." is not true for a wait of minutes. Whether the at-risk
   headline and its remedy (ADR-0032) change.

# Goal

A picture the server keeps refusing is not sent again at every pass. The
data the app spends on it falls to a small amount over time, and the
picture still goes up after the operator fixes the server, as `B234`
requires.

# Acceptance Criteria

- After a refused upload of the kinds the open questions settle on, the
  next send of that picture waits longer than one pass, by the rule
  chosen; a test drives repeated refusals and counts the sends.
- A picture refused this way is still stored once the server or proxy
  takes it, within the wait the rule names; `B234`'s test still passes.
- The rule holds for both senders: the core's own transfer pass and an
  upload handed to the shell (`F156`).
- The sync screen's words during the wait are true, by the answer to
  question 3.
- `core/doc/architecture/attachments.md`, the upload answer table, and
  `record_transfer`'s doc comment say the new rule.

# Evidence

- `F157`'s `50-result.md`, "Noticed", and its step 5 (redirect probe):
  4.4 MB per 5 s against a probe answering 307 and 301
- `core/crates/keepclone-core/src/application/sync.rs:30`, `:300-316`,
  `:493-512`
- `core/crates/keepclone-sync/src/http.rs:254-285`
- `core/crates/keepclone-sync/src/http/native.rs:115-134`
- `core/crates/keepclone-sync/src/transfer.rs:146-152`, `:897-961`
- `core/doc/architecture/attachments.md`, "What each answer to an
  upload does" and "A failed upload ends the uploads, not the pass, and
  the pass keeps its failure"

Proposed home: no milestone. v2.1 would fit if the maintainer reads
this as "a refusal ending in a state the person can act on"; its scope
is closed to tasks that lose data or block one already there, and this
does neither, so the placement is the maintainer's.
