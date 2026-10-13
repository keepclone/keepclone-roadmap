# D042 plan: tell operators to keep the proxy's upload limit above the server's

## Open to veto

Prepared under a lead while the maintainer was away. Each row is the
default taken; the alternative is what a veto would choose.

| # | Default taken | Alternative | Why the default |
|---|---|---|---|
| V1 | Document only. No message, binding, core or server change in this task. The core change is `B234`, filed by the lead in v2.1 | Widen this task with that core change | The proxy's limit is outside the server and cannot be published, so the operator has to be told whatever `B234` decides; `B234` reopens `T048`'s rule (a 413 is permanent), which is the maintainer's to settle |
| V2 | The words go where the cap is set: `backend/README.md` "Bounding one blob" (its last sentence becomes a short paragraph), the nginx sample's comment, and one sentence in `deployment.md` "Both proxy layouts work" pointing to the README | A new README subsection of its own | The operator reads the rule where they move the cap; one place states it, the others point to it |
| V3 | The rule is stated for any proxy; only nginx is named, with its `client_max_body_size` and its 1m default | A table of other proxies' defaults (Caddy, Traefik, HAProxy, Cloudflare) | The README's sample is nginx; other proxies' defaults are not checked here and change by version |
| V4 | Also amend the three pages that read a blob's 413 as "the cap was lowered after sealing" (`wire-contract.md`, `backend/doc/architecture/api.md`, `core/doc/architecture/attachments.md`): one clause each naming a proxy below the cap | Leave them; README and deployment.md only | "Keep docs true": each states what a 413 means, and a proxy's 413 is a second meaning a reader diagnosing a marked picture needs |
| V5 | No compose, `.env.example` or `application.yml` change; the compose comment on `KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE` stays | Add "a proxy in front has to clear it too" to that comment | The compose file has no proxy and its header already points to `deployment.md`; a third copy of the rule drifts |
| V6 | The rule reads "above the cap, with room to spare"; no formula | A formula such as cap + 1 MiB | The upload body is the sealed blob as is (`application/octet-stream`), so the cap is the body; the sample's 1 MiB margin over 10 MB already shows the room |
| V7 | The README names both outcomes the code gives: the proxy's 413, which the phone marks too large for this server for good, and a connection the proxy drops, which the phone retries on every sync while every later picture on it waits. The phone's words are paraphrased, not quoted | Name the 413 only; or quote the shell's strings | Both follow from the code (Analysis); a quote is a second copy of `mobile/` wording that drifts |
| V8 | The remedy named: fix the proxy's limit; a picture already marked stays marked on its phone, and the person deletes it from its note and attaches it again from the original | Say nothing about pictures already marked | The operator otherwise expects the fix to release them |
| V9 | Shown by a code trace and a reading of the changed pages; no stack with a proxy, no device check | An own stack with an nginx container at `1m` in front, and a phone or the core's `live_sync` tests against it | A new compose service and a device walk are out of proportion for a doc; the trace is at the line, and the risk it leaves is named below |

**Filed as `B234`.** With V1 alone, a picture refused by a proxy below
the cap stays marked for good on its phone after the operator fixes the
proxy, and a photo taken with the app's camera has no original to attach
again. `B234` is the core change for that; this task's words hold either
way, and its README paragraph is what `B234`'s last criterion updates.

## Analysis

What happens today, traced at cec38c62:

```text
SD  a picture between the proxy's limit and the server's cap

phone (core)                    proxy (nginx, 11m)     backend (cap 50 MB)
  | GET /server/info ---------------------------------------->|
  |<----------------------------------- max_blob_bytes 50 MB --|
  | attach a 20 MB picture: under 50 MB, sealed, kept pending
  | PUT /attachment/blobs/{hash}, 20 MB --->|
  |<-------------- 413, nginx's HTML page --|   (never reached)
  | blob_answer: 413 -> BlobExchange::TooLarge, body not read
  | transfer: blobs::mark_too_large, for good
  | tile: too large to upload; sync screen: too large for this server
```

```yaml
core:
  keepclone-sync/src/http.rs:189-215 blob_answer:
    413 -> BlobExchange::TooLarge, whatever the body (it is not read);
    a reset before the headers -> Unreachable::BeforeHeaders
    (http/native.rs:70-76) -> BlobExchange::Ended(Unreachable)
  keepclone-sync/src/transfer.rs:906-909:
    TooLarge -> blobs::mark_too_large; refused, never sent again
  keepclone-sync/src/transfer.rs:886-889:
    Ended(Unreachable) -> the row stays pending, the pass sends no
    other upload
  keepclone-sync/src/blobs.rs:246-259 pending(): oldest first, marked
    rows left out; so a picture the proxy keeps resetting is first
    every pass and holds back every picture sealed after it
  keepclone-sync/src/blobs.rs:194-200: only confirm() clears the mark,
    which needs the account to have stored those bytes
phone:
  mobile/lib/notes/pictures/delivery_mark.dart:31-34 tile and viewer:
    "Too large to upload", "Too large for this server. Delete it from
    the note."
  mobile/lib/sync/sync_words.dart:369-372 sync screen: "1 picture is
    too large for this server. Delete it from its note."
  device_picture_picker.dart:45-46: the camera is a picture source
server:
  backend logs nothing: the request ends at the proxy
nginx:
  client_max_body_size, default 1m; over it nginx answers 413 with an
  HTML page and its error log says "client intended to send too large
  body"
docs today:
  backend/README.md:59-62 the sample's comment: the rule, but not that
    11m follows the 10 MB default
  backend/README.md:119-121 "Bounding one blob": "A proxy in front has
    to clear the number too (client_max_body_size above)." Nothing on
    what a phone shows or how long it lasts
  doc/architecture/deployment.md:142-144: KEEPCLONE_WEB_URL and the
    server address "are all a reverse proxy needs"
  doc/architecture/wire-contract.md:236-238,
  backend/doc/architecture/api.md:309-313,
  core/doc/architecture/attachments.md:594-598: a 413 means the cap
    was lowered after the picture was sealed
  docker-compose.yml: no proxy; header comment points to deployment.md
```

`cairn context` on every page named: no slice, no trap, no ADR binding
that this change touches (`deployment.md` is bound by ADR-0038,
`wire-contract.md` by ADR-0001/0014 among others, `attachments.md` by
ADR-0014/0034/0038, `api.md` by ADR-0035; none states the 413's
meaning or a proxy's body limit). `B194` and `B195` also edit "Bounding
one blob".

## Implementation Strategy

Docs only. "Bounding one blob" keeps the cap's setting first; its last
sentence grows into a paragraph in the shape "When the nightly
clean-up runs" uses: the rule, what goes wrong and how it shows, where
the operator sees it, and the way out. The nginx sample's comment
gains that `11m` is for the default and moves with the cap, pointing
to that paragraph. `deployment.md` corrects "all a reverse proxy
needs" with the body limit and a link. The three pages that give a 413
one meaning gain a clause and a link.

The paragraph carries, in plain words:

- the proxy's body limit must stay above the per-blob cap, whatever
  it is set to; raise both together
- the phone checks pictures against the server's number, which it
  reads from `/server/info`, and cannot see the proxy's
- a picture between the two is refused by the proxy: the phone marks
  it too large for this server, for good; or, where the proxy drops
  the connection, it retries on every sync and the pictures after it
  wait
- the server's log shows nothing; the proxy's does (nginx: "client
  intended to send too large body")
- raising the proxy's limit afterwards releases no picture already
  marked; the person deletes it from its note and attaches it again

Rejected on the way: a server-side check (the server cannot see the
proxy); a health or smoke check through the proxy (the smoke test
talks to the backend directly and has no proxy to talk through); a
README formula for the margin (V6).

## Files to Modify

```yaml
backend/README.md:
  - the nginx sample's comment (59-61): 11m is for the default cap and
    moves with it; points to "Bounding one blob"
  - "Bounding one blob" (119-121): the paragraph above
doc/architecture/deployment.md:
  - "Both proxy layouts work" (142-144): a proxy also needs a body
    limit above the cap; link to the README section
doc/architecture/wire-contract.md (236-238): one clause, a proxy below
  the cap also answers 413
backend/doc/architecture/api.md (309-313): the same clause
core/doc/architecture/attachments.md (594-598): the same clause
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Rewrite the nginx sample's comment.
3. Write the paragraph in "Bounding one blob".
4. Amend `deployment.md` "Both proxy layouts work".
5. Add the clause to `wire-contract.md`, `api.md` and
   `attachments.md`.
6. Read each changed page as the operator, then as a developer
   diagnosing a marked picture: each claim matches the Analysis.
7. Run the Definition of done's checks.

## Boundaries

- **No file but the five pages above changes.** No Kotlin, Rust, Dart,
  `application.yml`, `docker-compose.yml`, `.env.example`, smoke test,
  message or binding. The 413 path stays as `T048` left it:
  `blob_answer`, `BlobExchange::TooLarge`, `mark_too_large`, the
  shell's words.
- **Do not mention Tomcat's swallow size or `max-swallow-size`.** That
  is `B195`'s, and its remedy is in code.
- **Do not state a highest cap the server accepts.** That is `B194`'s.
- **Do not name another proxy's default** (V3); state the rule for any
  proxy and nginx's setting.
- **Do not quote the shell's strings** in the README (V7); paraphrase.
- **No ADR changes.** None states the 413's meaning or a proxy's body
  limit; ADR-0035 §5 (the proxy bounds the rate) stays as it is.
- **No core change** for the bodiless 413 (V1); that is `B234`.

## Definition of done

Product checks (docs only; no backend, core or mobile suite applies):

```sh
cairn arch check
```

```sh
cairn adr check
```

```sh
roady task check
```

```sh
sh "$(git config core.hooksPath)/pre-commit"
```

Assumptions about the tree at cec38c62, checked before the first edit:

- `client_max_body_size` appears only in `backend/README.md`, outside
  `frontend/`.
- The sentences quoted in the Analysis are at the lines named.
- `blob_answer` maps every 413 to `TooLarge` without reading the body,
  and only `blobs::confirm` clears the `too_large` mark.
- `blobs::pending` sends the oldest sealed picture first.
- `docker-compose.yml` has no proxy service.
- The phone's words for a marked picture are in `delivery_mark.dart`
  and `sync_words.dart`, as in the Analysis.

## Risks

- **Which outcome a phone sees is not proven here.** Whether a phone
  reads nginx's early 413 or a dropped connection depends on nginx's
  lingering close and on `reqwest` reading an answer that arrives
  while it is still sending. The doc names both and claims neither is
  the usual one; a reviewer with nginx in front could show otherwise.
- **`B194` and `B195` edit the same section.** The paragraph is kept
  separate from the cap's sentences, so whichever lands second merges
  by hand without rewording this one.
- **The paraphrase drifts from the shell's words.** It names the mark
  ("too large for this server"), not the sentence; a rename in
  `mobile/` that changes the meaning would make it false.
