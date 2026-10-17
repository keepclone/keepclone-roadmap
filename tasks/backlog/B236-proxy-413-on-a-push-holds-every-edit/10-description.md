# Keep edits going out after a proxy, not the server, refuses a push as too large

# Abstract

A reverse proxy whose body limit is below the server's answers a push
of edits with its own 413, and the phone takes that for the server's
permanent refusal: every edit in that push is held as refused for good
and never sent again, even after the operator raises the proxy's
limit. The person keeps typing on one phone and nothing of it reaches
the other.

# Context

Read, not run, while preparing B234 at 106ba3cb:
`core/crates/keepclone-sync/src/push.rs:236-238` and `:322-334` hold
every row of a push answered 413 as permanently refused. The server's
own 413 always carries the body `blob_too_large`
(`backend/.../ApiExceptionHandler.kt:108-110`); a proxy's 413 carries
its own page. B234 teaches the core to tell the two apart for a
picture upload; a push has the same misreading. D042 documents that
the proxy's body limit follows the blob cap, which is the operator's
side of it.

Proposed placement: v2.1, beside B234, which it depends on for the
way a 413 is told apart. It loses data for good, which the milestone's
goal rules out.

# Goal

A push a proxy refuses as too large is sent again once the proxy is
fixed; nothing the person typed is held as refused for good unless
the server itself said so.

# Acceptance Criteria

- A push answered 413 with no `blob_too_large` body is sent again on a
  later pass; no row of it is marked refused for good.
- A push answered 413 with the server's body keeps today's handling.
- The fake server's proxy (B234) has a push case; the test runs red
  at the base.

# Evidence

Not run. B234's preparer read the code paths named above.
