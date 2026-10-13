# Result — D042

## Commit

Committed on the task branch `doc/D042-proxy-upload-limit-above-the-servers`
as `75005fad`, from main `535608fe`, with the maintainer's permission
passed on by the lead:

```text
doc(backend): tell operators the proxy's body limit follows the blob cap

The README stated that a proxy has to clear the per-blob cap, but not
that the nginx sample's 11m is for the default 10 MB cap and has to
move with it, nor what a phone does when a proxy below the cap refuses
a picture: marks it too large for good on a 413, or retries it on every
sync while later pictures wait. deployment.md said the origin and the
address are all a proxy needs, and three pages read a blob's 413 as
only a lowered cap.

Closes D042
```

Steps the lead's brief took over from the skill: no `roady task start`,
no `roady task review`, no store commit (the lead commits the store);
the commit in the worked repository was made here.

## Summary

Docs only (V1). The rule now sits where the cap is set: "Bounding one
blob" in `backend/README.md` says the proxy's body limit must stay above
the cap whatever it is set to, what a phone does when it is not (V7's
two outcomes), where the refusal shows (the proxy's log, not the
server's) and that fixing the proxy releases no picture already marked
(V8). The nginx sample's comment says its `11m` is for the default cap.
`deployment.md` lists the body limit among what a proxy needs. The three
pages that gave a blob's 413 one meaning now name a proxy below the cap
too. Where to look: the README paragraph is the substance; the rest are
one clause each.

## Acceptance Criteria

Base is `535608fe`, tip `75005fad`. Each `git grep` below was run over
both revisions in one call; a phrase found only at the tip is one the
change added.

1. **"Bounding one blob" states the rule, the phone's outcome, that
   fixing the proxy releases nothing, and the proxy's log.**
   `git grep -n -e "client intended to send too large body" -e "whatever
   the cap is set to" -e "releases no picture already" -e "The server
   logs nothing" -e "If the proxy answers 413" -e "If the proxy drops
   the connection" 535608fe 75005fad -- backend/README.md`: six hits, all
   at `75005fad` (lines 123-135), none at the base. Read against the
   Analysis: the 413 outcome follows `http.rs:207` and
   `transfer.rs:906-909`; the dropped-connection outcome follows
   `transfer.rs:886-889` and `blobs.rs:254` (oldest first, so later
   pictures wait); "releases no picture" follows `blobs.rs:197`, the one
   write that clears the mark, in `confirm`.
2. **The nginx comment says `11m` is for the default cap and moves with
   `KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`.** `git grep -n -e "11m is for
   the default" -e "it has to move with" -e
   "KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE (\"Bounding" 535608fe 75005fad --
   backend/README.md`: three hits at `75005fad` lines 59-61, none at the
   base.
3. **`deployment.md` names the body limit and points to the README.**
   `git grep -n -e "are all a$" -e "limit above the per-blob cap are
   all" -e "bounding-one-blob" 535608fe 75005fad --
   doc/architecture/deployment.md`: the base's line 142 ends "are all a"
   after only the origin and the address; the tip's line 143 lists the
   body limit, and line 147 links `backend/README.md#bounding-one-blob`.
4. **The three 413 pages also name a proxy below the cap.** `git grep
   -n -i proxy 535608fe 75005fad -- doc/architecture/wire-contract.md
   backend/doc/architecture/api.md
   core/doc/architecture/attachments.md`: new at the tip only:
   `wire-contract.md:238`, `api.md:312-313`, `attachments.md:226, 431,
   601`. Every base hit is about something else (rate limiting, a
   captive portal, a 403, a slow body) and is unchanged.

## Changes

- `backend/README.md`: the nginx sample's comment ties `11m` to the
  default 10 MB cap and its variable; "Bounding one blob" gains two
  paragraphs: the rule and what a phone does, then the way out.
- `doc/architecture/deployment.md` "Both proxy layouts work": the body
  limit is the third thing a proxy needs, with a link to the README.
- `doc/architecture/wire-contract.md`: a 413 can also be a proxy's below
  the published number.
- `backend/doc/architecture/api.md`: the same clause; "the 413 body"
  became "the server's 413 body".
- `core/doc/architecture/attachments.md`: the same clause in the upload
  answers table, the trap block's `pending:` line and the `too_large:`
  case (the last two beyond the plan's forecast; see the log).

## Tests

No product suite applies (docs only). Run in the slot at the tip:

- `cairn arch check`: no findings
- `cairn adr check`: no findings
- `roady task check`: no findings
- pre-commit hook, at the commit: three "no findings", commit made
- added lines over 80 columns: `grep -nE "^\+[^+].{80,}"` on the diff
  against the base found none
- added lines naming another proxy, Tomcat's swallow size or a version
  number (`caddy|traefik|haproxy|cloudflare|swallow|[0-9]+\.[0-9]+`):
  none

Not done (V9): no stack with nginx in front, no device check. Which of
the two outcomes a phone sees behind nginx is not shown; the README
names both.

## Documentation

Changed: the five pages above. Left alone, by the Boundaries:
`docker-compose.yml` (V5), `.env.example`, `application.yml`, every ADR,
Tomcat's swallow size (`B195`), the highest cap (`B194`).

## Follow-up

- `B234` (filed by the lead) changes what a proxy's 413 does; its last
  criterion updates the README paragraph written here.

Noticed:

- `core/doc/architecture/application-api.md:485` says `TooLarge` means
  "the account refused it with a 413"; a proxy's 413 gives the same
  mark. Outside this task's five pages; `B234` would touch it.
