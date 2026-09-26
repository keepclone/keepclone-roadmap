# Leave the transfer pass running when a sign-out is refused

# Abstract

`Session::sign_out` cancels the transfer pass first and only then asks
the open account to close. The close is refused when an editor will not
seal (`close_every_editor`), and the account is put back open. By then
the call in flight has been dropped and `PassFinished { Cancelled }`
raised: an upload started over, or a download lost, for a sign-out that
did not happen. The next `TransferPass` starts again, so nothing is
lost but the transfer's progress.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`refused_sign_out_cancels`). Read on `feat/F150-park-the-transfer-pass`.

```yaml
core/crates/keepclone-core/src/application/session.rs (F150):
  353-368  sign_out: `let mut events = self.cancel_transfer();` first,
           then `self.closed()`; a refusal answers with the cancel's
           events
  419-421  cancel_transfer: the open application's cancel
  458-465  closed(): close_every_editor() refused -> the application is
           put back (`self.held = Held::Open(application)`) and the
           refusal returned
```

Small: a refused sign-out is rare (an editor that cannot seal) and a
cancelled transfer costs only its progress. Filed so the cancel order
is not copied into `F151`'s record-pass cancel, which also runs on
sign-out.

# Goal

A sign-out that is refused leaves the transfer pass in flight as it
was; a sign-out that goes through cancels it before the account closes.

# Acceptance Criteria

- A session test: a transfer parked at the network, an editor that
  refuses to seal, `SignOut`: the reply is the refusal, no
  `PassFinished { Cancelled }` is raised, and the call's answer, when
  it arrives, is stepped. Red on F150's tip.
- The existing sign-out-cancels test still passes.
- `core/doc/architecture/attachments.md`'s cancel paragraph says a
  sign-out cancels once the account closes.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file" (`refused_sign_out_cancels`)
- `core/crates/keepclone-core/src/application/session.rs:353-368,
  419-421, 458-465` (on F150's branch)
- Depends on `F150`: the cancel on sign-out is its

# Cancelled

F150 fixed this before it landed (b76b8adb): the cancel moved into
`Session::closing()`, after `close_every_editor` succeeds, so a refused
sign-out leaves the transfer pass in flight; pinned by
`a_refused_sign_out_leaves_the_transfer_in_flight` in tests/session.rs.
