# Log — D042

- 2026-10-13 prepared from main cec38c62 under a lead, docs only (V1). The preparer's SIGNAL (a proxy's own 413 marks a camera photo too large for good) is a core finding, filed by the lead as B234 in v2.1 (it loses data); D042's words stand either way.

## Execution (main 535608fe, under a lead)

- The plan's assumptions held at 535608fe. `client_max_body_size` is only in `backend/README.md` (lines 62, 121) outside `frontend/`. The quoted sentences are at the lines named; `wire-contract.md`'s starts at 235, not 236. `blob_answer` maps 413 to `TooLarge` with no body read (`http.rs:207`). Only `blobs::confirm` writes `too_large = 0` (`blobs.rs:197`). `blobs::pending` orders by `sealed_at` (`blobs.rs:254`). `docker-compose.yml` has services `db` and `backend` only. The phone's words are at `delivery_mark.dart:31-34` and `sync_words.dart:370-371`.
- Beyond the plan's one clause in `attachments.md`: two more places on that page gave a 413 one meaning and are amended the same way. The trap block's `pending:` line said "The server's 413 stays the only thing that marks one"; the RFC008 `too_large:` case said a 413 "needs the server's limit lowered". Same page, same criterion.
- `api.md`: "The 413 body names no number" became "The server's 413 body", since the paragraph now names a proxy's 413 too.
- README remedy (V8) says a photo from the app's camera "may have" no copy outside the app. "May", not B234's "has no original": whether the camera app the intent opens keeps its own copy was not checked here.
- Steps the lead's brief took over: no `roady task start` or `roady task review`, no store commit; this slot's commit was made with the maintainer's permission passed on by the lead.
- 2026-10-13 review round 1 at 75005fad: exit accept, 0 findings, no RFC; the reviewer read every claim in the code. Noticed, not changed: README.md:122 "let a body over the cap through" can be read literally; B234 takes application-api.md:485 and the three passages that hold only for the server's own 413 (noted in B234's description by the lead).
