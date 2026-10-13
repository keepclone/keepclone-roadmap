# Tell operators to keep the proxy's upload limit above the server's

# Abstract

An operator who raises the server's per-attachment limit but leaves the
reverse proxy's upload limit at the README sample's `11m` gets pictures
the phone accepts and the proxy refuses; the phone takes the proxy's
refusal for the server's and marks each such picture too large for good.
Nothing shows this at setup. The README's nginx sample states the rule,
but not that its `11m` follows the default cap and has to move with it,
nor what a phone shows when the proxy is below the cap.

# Context

Found in `T048`'s preparation, 2026-09-27. `T048` makes the cap the
server's to set (`KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`) and publishes it
on `/server/info`, which the device then refuses pictures against
before sealing them.

```yaml
read at cec38c62 (main, 2026-10-13):
  backend/README.md:59-62 (the nginx sample):
    "nginx refuses bodies over 1m by default, and that 413 would reach
    a device as 'this attachment will never be accepted'. Clear the
    per-blob cap (keepclone.attachment.max-blob-size) with room to
    spare."  client_max_body_size 11m;
  backend/README.md:107-121 "Bounding one blob" (T048): the cap, its
    Compose variable, /server/info; ends "A proxy in front has to
    clear the number too (client_max_body_size above)." Not said:
    that 11m is for the default cap and moves with it, what a phone
    shows when the proxy is below it, that it lasts after the proxy
    is fixed, or where the operator sees it
  doc/architecture/deployment.md:142-144: "KEEPCLONE_WEB_URL and the
    server address a device is given are all a reverse proxy needs"
  core/crates/keepclone-sync/src/http.rs:207 - any 413 on a blob call
    is BlobExchange::TooLarge; the body is not read
  core/crates/keepclone-sync/src/transfer.rs:906-909 - TooLarge ->
    blobs::mark_too_large, for good (T048 keeps it so: "A refusal
    stays permanent")
after T048:
  /server/info names the server's cap; the proxy's is not the
  server's to know, so a proxy below it is invisible until a picture
  between the two is refused
```

The failure is silent at setup and permanent per picture: the device
attaches a picture under the published cap, the upload meets the
proxy's 413, and the sync screen names the note as holding a picture
too large for this server (`F135`) though the server would take it.
The request never reaches the server, so its log shows nothing; the
proxy's own log is where it shows.

Kept apart from its two neighbours in the same README section:
`B195` is the server's own body setting (Tomcat's swallow size, a
dropped connection retried forever), `B194` the highest cap the
server can honour. This task names neither.

Decided (open to veto in `30-plan.md`): **document, do not detect.**
The README states the rule where the cap is set, the nginx sample
says its `11m` follows the default cap, and `deployment.md` names the
body limit among what a proxy needs. No message, binding, core or
server change. The core change, reading a 413 without the server's
`{"error": "blob_too_large"}` body as a failed upload rather than a
mark for good, is `B234`, its own task; these words stand either way.

# Goal

An operator who changes the per-blob cap learns, where they change it,
that the proxy's body limit has to follow it and what happens if not.

# Acceptance Criteria

- `backend/README.md`'s "Bounding one blob" says that a reverse
  proxy's body limit must stay above the cap whatever the cap is set
  to, what a phone shows when it does not, that raising the proxy's
  limit afterwards does not release a picture already marked, and
  that the proxy's log, not the server's, shows the refusal.
- The nginx sample's comment says its `11m` is for the default cap
  and moves with `KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`.
- `doc/architecture/deployment.md` no longer says a proxy needs only
  the origin and the address; it names the body limit and points to
  the README.
- The pages that read a blob's 413 as "the cap was lowered after the
  picture was sealed" (`doc/architecture/wire-contract.md`,
  `backend/doc/architecture/api.md`,
  `core/doc/architecture/attachments.md`) also name a proxy whose body
  limit is below the cap.

# Evidence

- `T048`'s `30-plan.md` (the cap published on `/server/info`, V9 the
  operator's lever, Boundaries: the 413 path does not change),
  2026-09-27
- `backend/README.md:59-62, 107-121`,
  `doc/architecture/deployment.md:142-144`,
  `core/crates/keepclone-sync/src/http.rs:207`, `transfer.rs:906-909`
  at cec38c62
