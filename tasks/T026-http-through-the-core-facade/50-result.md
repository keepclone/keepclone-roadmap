# Result

A shell now drives the whole path from a server address to an open
account through one `dispatch`, in plain data, knowing at every moment
which of three phases the device is in — and a native binding
constructs the thing it dispatches to while naming `keepclone-core` and
nothing behind it.

## What is there

```yaml
core/crates/keepclone-core/src/application/session.rs   (new)
  Session<S, H = NativeHttp, C = SystemClock> in front of Application:
  the phase read off the keyring, the token and the database binding;
  Start settling it; the routing table; Enrol, the repair-and-enrol,
  Open, SignOut and the server-side sign-out; EnrolmentError as a
  refusal; the server description with the version floor derived once
core/crates/keepclone-core/src/application/lifecycle.rs (new)
  owns(&Command) and the eight open-account commands — the passphrase
  read, set and removed, the repair, the recovery kit, the API keys
  listed, minted and revoked — plus the four AccountError kinds only
  this group meets
core/crates/keepclone-core/tests/session.rs             (new, 31 tests)
core/crates/keepclone-core/tests/live_session.rs        (new, 2 ignored)
  every `use` line names keepclone_core and the standard library is
  reached for by full path: the file is the proof of the first gap
  T026 was filed for

application/messages.rs   +15 Command, +10 Reply, +17 Failure,
                          +1 CoreEvent, +3 types. Appends only; nothing
                          existing renamed, reshaped or reordered
application.rs            +2 mod lines, the new names on the pub use,
                          ONE arm in dispatch, not_a_write cut to the
                          variant name
lib.rs                    pub use application::{Application, Phase, Session}
secret.rs                 a hand-written Serialize beside the
                          hand-written Deserialize
account/keys.rs           Account::restore_key_material()
enrolment.rs              server_info / create_account delegate to two
                          port-only free functions; a pub(crate)
                          storage() accessor behind the native cfg
```

Pages: `core/doc/architecture/application-api.md` (the session, the
phase chart, the routing rule, `Start` versus `Phase`, why a secret is a
type here too, what each shape carries), `core/doc/architecture/account.md`
(the phases beside the ladder, why there is no locked phase, the
revocation drop, the binding's debt extended to the vocabulary and to
the secret store's own message, and why the defaults must go when the
native `cfg` does), `core/doc/slices/application/application.md`,
`core/doc/architecture.md`'s two index rows, `doc/toolbox.md`'s live
row, and one sentence on ADR-0038's `built_note`.

## Where it sits

One commit, `ac445e2`, on `feat/T026-account-lifecycle`, on top of
`a27ef6e` — `F108`, the editor session. Two things needed deciding
rather than merging where the two units meet, and both are argued in
`40-log.md`: a `Start` the open account refuses is passed through and
leaves the phase alone, and leaving the open phase closes every editor
session through the same call a `Start` makes, so the edit a note owes
is brought due rather than left sitting past every pass — which is what
the revocation path, where the records stay, would otherwise have lost.

## The gate

Run from the worktree root on `feat/T026-account-lifecycle`.

```yaml
cd core && cargo fmt --check:                              clean
cd core && cargo clippy --all-targets -- -D warnings:      clean
cd core && cargo test:                                     all green
wasm32 clippy -p keepclone-wasm -- -D warnings:            clean
cargo test -p keepclone-core --test session:               33 passed
cargo test -p keepclone-core --test application:           27, unedited
cargo test -p keepclone-core --test application_editor:    38, unedited
cargo test -p keepclone-core --test enrolment
                             --test account_keys:          unedited, green
cairn arch check:              10 findings (notices), no error — as today
```

Every mechanical line answers what the Definition of done says:
no secret-bearing `String` in `messages.rs`; no `usize`, `u64`, `Range`
or `cfg` there; no `{command:?}` in `application.rs`; one `enum Phase`;
every `use` in `live_session.rs` naming `keepclone_core`; `NativeHttp`
and `SystemClock` named only in `session.rs`; and nothing under
`core/bindings`, `frontend/`, the manifests or F103's and F107's test
files moved.

**The live run was taken**, against a stack of this branch's own under
`-p keepclone-t026` on 8093, with only the `backend` service named so
the web image was never built. `live_account` 6 passed, `live_session`
2 passed, 0 failed. Taken down with `down -v`.

## The baseline criterion

No secret reaches a string this API hands out. Every secret-bearing
field in the vocabulary is a `SecretString`; `not_a_write` names the
variant only; the `Display` of `AccountError`, `EnrolmentError` and
`SecureStoreError` was read variant by variant and none interpolates a
secret (the check is written out in `40-log.md`). The claim is pinned by
`no_secret_given_or_answered_reaches_any_string_this_api_produces`, and
that test was made to fail once — `SecretString`'s `Debug` temporarily
printing its value — before being restored.

## Cost

```yaml
du -sh core/target:  14G
worktree:            {keepclone}/keepclone/.claude
                     worktrees/agent-abc00d23343b475d7
```

## What is next

`F110` bridges this vocabulary; `F111` draws the screens. Three
follow-ups are in `40-log.md`: a failed `Open` or close loses the
database, `KeysUnusable` has no test through the command layer, and the
account screen's server address is still a facade reader rather than a
command.
