# F131 — plan

## Analysis

```yaml
session.rs:227-241 settle:     NoAccount unless bound && keyring && token
session.rs:244-250 moved_to:   PhaseChanged exactly when the phase moved
session.rs:352-363 sign_out:   both entries gone, tables emptied (via
                               enrolment.rs:184-189) -> NoAccount
session.rs:391-400 the drop:   token entry alone gone, keyring and
                               records kept -> NoAccount
session.rs:438-452 says_signed_out: a refusal, PassFinished or
                               TransferFinished carrying SignedOut
messages.rs:773 PhaseChanged { phase }; :1283 Phase, a unit enum
mobile/lib/main.dart:131-144   PhaseRoute switches on Phase's constants
mobile/lib/auth/connect_screen.dart:235-239 the standing copy
```

The two paths to `NoAccount` leave different states on the device, and
the server's is recognisable after a restart: keyring and bound database
held, no token. So the cause is a property of the state, derived in the
two places that set the phase, not an event to remember. Which server
reason it was is not knowable (`10-description.md`).

## Decided here — the shape

| | shape | for | against |
| --- | --- | --- | --- |
| A | `Phase::NoAccount { cause: Option<NoAccountCause> }` | the cause rides what a shell routes on; `PhaseChanged` and `Reply::Phase` carry it unchanged, so a restart needs no second read; a cause on `Open` is unrepresentable; `CoreEvent` itself is untouched (no conflict with F125's new variant); F099 reads `{type:"noAccount",cause:{type:"signedOut"}}` from the one event it already routes on | `Phase` stops being a unit enum: the Dart side becomes a sealed class and every `Phase.noAccount`/`.enrolled`/`.open` in `mobile/` changes; revises the API page's "Phase has no payload" |
| B | `PhaseChanged { phase, cause }` and `Reply::Phase { phase, cause }` | `Phase` stays a Dart enum; less churn | a cause beside `Open` is representable; two carriers kept in step by hand; a shell merges two fields |
| C | a separate event (a `Notice` variant, or `SignedOutByServer`) | `Phase` untouched | `Notice` is an account-scoped copy record, acknowledged only while open (`AcknowledgeNotice` is refused in `NoAccount`); two events for one transition that F099 must order; a restart needs another read |

**Recommendation: A**, taken as the default below. The core supplies the
typed cause and never wording; the shell owns the sentence.

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | shape A | B, or C (table above) |
| V2 | names: field `cause`, type `NoAccountCause`, variant `SignedOut` — the name `Failure`, `PassOutcome` and `AccountState` already give the server refusing the token | `SignedOutByServer`; field `reason` |
| V3 | one server cause; revoked, inactive and unknown token are not told apart | a backend 401 body code (a wire and ADR-0003 change, not F131's) |
| V4 | no cause for an own sign-out: the shell holds its `Done`, and after a restart nothing tells it from a fresh install | a `SignedOutHere` variant on the transition only |
| V5 | the cause is derived from the state (`bound && keyring && !token`), so a keychain that lost the token alone says "signed out" too — the right advice either way | a persisted mark written by the drop, to tell the two apart |
| V6 | the cause lasts as long as the state (until a join or a sign-out), not "until seen" — Keep keeps "signed out" on its sign-in screen until you sign in | an acknowledge command |
| V7 | the shell mapping is in scope, which is `B060` whole: F131 closes `B060` (footer `Closes F131, Closes B060`) | F131 only compiles the shell; `B060` stays |
| V8 | the sentence: "This device was signed out. Its notes are still here — join the same account again to sync them." | Keep's bare "You've been signed out." |
| V9 | `T035` not folded: the bootstrap drop stays late; F131 pins that the cause rides it when it lands | fold T035's first half here |
| V10 | `B069` not folded (different change: routes pushed over the open phase) | fold it; both touch `main.dart` |

## Implementation strategy

- `messages.rs`: `Phase::NoAccount { cause: Option<NoAccountCause> }`,
  `Phase` gains `#[serde(rename_all_fields = "camelCase")]` like its
  neighbours; `NoAccountCause { SignedOut }`, tagged like `NoticeCause`,
  doc saying what it means and what it cannot tell.
- `session.rs`: one private function names "the state the server's drop
  leaves" and both `settle` and `the_server_signed_this_device_out` use
  it, so the live drop and a restart cannot disagree; `sign_out` and
  `new_with` give `cause: None`; `out_of_phase` matches `NoAccount { .. }`.
- `moved_to` compares whole phases, so `NoAccount{SignedOut}` → `SignOut`
  announces `NoAccount{None}`: the notes it named are gone.
- Shell: `PhaseRoute` passes the cause to `ConnectScreen`, which draws the
  sentence above its standing copy only for `SignedOut`.
- Rejected: inferring inactivity from `last_pull_at` (a guess, and the
  advice is the same); a `Notice` (above); a new storage mark (V5).

## Files to modify

```yaml
core/crates/keepclone-core/src/application/messages.rs  Phase, NoAccountCause
core/crates/keepclone-core/src/application/session.rs   settle, drop, sign_out
core/crates/keepclone-core/tests/session.rs             the cases below
core/bindings/flutter/src/actor.rs                      its PhaseChanged tests
mobile/packages/keepclone_core/**                       regenerated, not edited
mobile/lib/main.dart                                    the phase switch
mobile/lib/auth/connect_screen.dart                     the sentence
mobile/test/phase_route_test.dart, test/auth/connect_screen_test.dart,
  test/core/core_client_test.dart, test/auth/no_secret_is_rendered_test.dart
core/doc/architecture/application-api.md  SC diagram, Start table,
                                          "Phase has no payload"
core/doc/architecture/account.md:337-355  the phases
mobile/doc/architecture/auth.md           what the connect screen says
```

Rebase notes for `messages.rs` (other tasks' additions, not F131's):
B068 `Failure::NoteNotInTrash { note_id }`; F125 `Delivery` on
`CardAttachment`, `CoreEvent::AttachmentsArrived { hashes }`,
`Status.notes_with_pictures_too_large`; F128 the `LabelsCarried` read
with `CarriedLabel` and `LabelCoverage`. Regenerate from the rebased
tree, never merge generated files.

## Task checklist

- [ ] Baseline: the done gate on the untouched tree.
- [ ] Core tests first, each seen red: the load-bearing list below.
- [ ] `Phase`, `NoAccountCause`; `session.rs`; `actor.rs` tests.
- [ ] Core gate green; regenerate, collision check empty.
- [ ] Shell: the phase switch, the connect screen sentence, the tests.
- [ ] Docs: `application-api.md`, `account.md`, `mobile/doc/architecture/auth.md`.
- [ ] Full done gate; `50-result.md` names V1–V10 as taken or vetoed.

## Load-bearing tests (each red first; the mutation a reviewer repeats)

| claim | mutation that must turn it red |
| --- | --- |
| a pass refused 401 drops to `NoAccount` with `cause: SignedOut`, on the event and on `Phase` (extend `a_server_side_sign_out_drops_the_token_and_keeps_the_keyring`) | the drop moves to `cause: None` |
| a transfer pass refused 401 reaches the same phase, cause included | same mutation |
| after an `Opened { bootstrap: SignedOut }`, the next pass's drop carries the cause (T035's path) | same mutation |
| a restart after the server's drop settles to `NoAccount{SignedOut}` and raises no `PhaseChanged` against the live value | `settle` gives `cause: None` |
| an own sign-out, from open, announces `NoAccount{None}` and a restart after it settles the same | `settle` derives the cause from `!token` alone |
| a fresh install settles to `NoAccount{None}` | same mutation |
| a sign-out on a device the server dropped announces `NoAccount{None}` | `moved_to` compares the discriminant only |
| the serde form: `{"type":"phaseChanged","phase":{"type":"noAccount","cause":{"type":"signedOut"}}}` | `NoAccountCause` loses its `tag` |
| widget: the connect screen under `NoAccount{SignedOut}` shows the sentence; under `NoAccount{None}` it does not; a live `PhaseChanged` from open to `NoAccount{SignedOut}` shows it | the screen ignores the cause / shows it always |

## Boundaries

- No wire change: `keepclone-sync`'s HTTP adapter, the backend and the
  401 handling stay as they are. `live_sync` is not part of the gate.
- No new storage, no new secret entry, no migration (V5).
- `CoreEvent` keeps its variants and fields; only `Phase` changes.
- `Failure::SignedOut`, `PassOutcome::SignedOut`, `says_signed_out` and
  what the drop removes (the token alone) do not change.
- The bootstrap path's timing is T035's; the routes left over the phase
  are B069's. Neither is touched.
- No wording in the core; no string in `messages.rs` or its docs that a
  shell would copy.
- `frontend/` is read, never edited.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  2>&1 | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd mobile && fvm dart format .                            # diff unchanged
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -rn "NoAccountCause" mobile/packages/keepclone_core/lib/src/rust \
  | wc -l                                                 # > 0
grep -rn "Phase has no payload" core/doc                  # nothing
git diff --stat core/crates/keepclone-core/fixtures      # nothing
```

The generator runs `cargo expand` and inherits `CARGO_TARGET_DIR`.

## Risks

- `NoAccountCause` collides with a bare name elsewhere (T064's trap):
  the collision line above prints it.
- The regeneration moves more than `Phase` (generator drift): the
  `mobile/packages` diff names only `Phase`/`NoAccountCause` changes.
- A test fake answering `Reply.phase` keeps a unit-enum habit and hides
  the cause: the widget tests drive `ConnectScreen` through `PhaseRoute`.
- The sync screen can cover the sentence until B069 lands; the widget
  test drives the route root, and the log says so.
