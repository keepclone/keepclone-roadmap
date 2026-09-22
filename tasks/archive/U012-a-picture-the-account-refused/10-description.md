# Say what a picture refused as too large looks like in the status

# Abstract

A picture the server refused as too large is filtered out of what the
account owes, so the status reads `Healthy` with nothing undelivered
while the picture exists on one device only — and no surface mentions
it.

# Context

The engine marks a blob the server refused and then stops counting it:

```yaml
blobs.rs:222   mark_too_large(address)
blobs.rs:245   the owed query is "state = ? AND too_large = 0"
engine.rs:610  owes_uploads() therefore answers false
status.rs      has_undelivered_work is false; health is Healthy
```

That filter is specified behaviour, not a slip: a blob that will never
be accepted is not work in progress, and counting it forever would make
every account look permanently behind. The consequence is the gap — the
picture is on this device and on no other, the account is not going to
carry it, and the status is the one surface that would normally say so
and says nothing.

`F077` answered the same question on the Dart shell: it told the person
which attachment was too large, in the note and on the sync screen.
Whether `F115`'s sync surface and `F116`'s pictures inherit that, and
from what, is open — the core now answers a typed `Status` and a shell
only draws it.

## The question

What should the person see? Candidates, none chosen:

```yaml
a status that says it:    a fact or a count on Status, so every sync
                          surface can mention it. Costs ADR-0032 a
                          new thing to classify
a note-level surface:     the picture itself carries the refusal, the
                          way F077 did — nothing in the status moves
nothing:                  the person was told once, when the upload
                          was refused, and that was enough
```

Keep has no counterpart: Google's size limits are not a thing a person
meets per picture in the same way, so this is a call rather than a
lookup.

# Goal

It is decided what the app says about a picture the account refused, and
the decision is written where `F115` and `F116` will read it.

# Acceptance Criteria

- The question is answered with the maintainer, and the answer is
  recorded — on `core/doc/architecture/application-api.md` if it changes
  the status, in `F115`/`F116` if it is only a screen.
- If the answer moves the core, a follow-up task carries it; this one
  does not implement.
- `F115` and `F116` say what they draw for it, rather than inheriting
  `F077`'s wording silently.

# Evidence

- `F109`'s `50-result.md` — the review that raised it
- `core/crates/keepclone-sync/src/blobs.rs:222`, `:241-250` — the mark
  and the filter
- `core/crates/keepclone-sync/src/engine.rs:610` — `owes_uploads`
- `core/crates/keepclone-core/src/application/status.rs:105` —
  `has_undelivered_work`
- `F077` — what the Dart shell said about a too-large attachment
- `ADR-0032` — the two axes a new fact would have to fit
