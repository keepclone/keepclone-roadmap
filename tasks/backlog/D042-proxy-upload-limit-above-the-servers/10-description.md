# Tell operators to keep the proxy's upload limit above the server's

# Abstract

An operator who raises the server's per-attachment limit but leaves the
reverse proxy's upload limit at the README sample's `11m` gets pictures
the phone accepts and the proxy refuses; the phone takes the proxy's
refusal for the server's and marks each such picture too large for good.
Nothing shows this at setup, and the only guard is one comment in the
README's nginx sample, which names a number rather than the rule that
the proxy's limit must stay above the server's.

# Context

Found in `T048`'s preparation, 2026-09-27. `T048` makes the cap the
server's to set (`KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`) and publishes it
on `/server/info`, which the device then refuses pictures against
before sealing them.

```yaml
read at eb105d44:
  backend/README.md:54-57 (the nginx sample):
    "nginx refuses bodies over 1m by default, and that 413 would reach
    a device as 'this attachment will never be accepted'. Clear the
    per-blob cap (keepclone.attachment.max-blob-size) with room to
    spare."  client_max_body_size 11m;
  core/crates/keepclone-sync/src/http.rs:178 - any 413 on a blob PUT
    is BlobExchange::TooLarge; the body is not read
  core: Delivery::TooLarge -> the too_large mark, for good (T048
    keeps it so: "A refusal stays permanent")
after T048:
  /server/info names the server's cap; the proxy's is not the
  server's to know, so a proxy below it is invisible until a picture
  between the two is refused
```

The failure is silent at setup and permanent per picture: the device
attaches a picture under the published cap, the upload meets the
proxy's 413, and the sync screen names the note as holding a picture
too large to send (`F135`) though the server would take it.

## Open questions

- **Document, or also detect.** The default: the README's deployment
  section states the rule (the proxy's body limit clears the server's
  cap plus the envelope, whatever the cap is set to) where the cap's
  setting is described, and the sample says so rather than naming a
  bare `11m`. The alternative adds a core change (its own task): a
  413 without the server's `{"error": "blob_too_large"}` body is read
  as a route failure, retried, rather than a mark for good.

# Goal

An operator who changes the per-blob cap learns, where they change it,
that the proxy's body limit has to follow it and what happens if not.

# Acceptance Criteria

- `backend/README.md` says, beside the cap's setting (T048 adds it
  under "Bounding what an account stores" or next to it), that a
  proxy's body limit must clear the cap, and what a device does when
  it does not.
- The nginx sample's comment states the rule, not only the number for
  the default.
- If the maintainer takes the alternative, the core task is filed.

# Evidence

- `T048`'s `30-plan.md` (the cap published on `/server/info`, V9 the
  operator's lever, Boundaries: the 413 path does not change),
  2026-09-27
- `backend/README.md:54-57`, `core/crates/keepclone-sync/src/http.rs:178`
  at eb105d44
