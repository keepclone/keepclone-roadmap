# Log — B176

- 2026-10-10 prepared from main `7a590648` against the tree B049
  leaves; `depends_on: B049`. Held in backlog. The preparer reported a
  signal on rows 1, 2 and 11: "start over removes the keys. A person
  with no recovery kit and no other signed-in device loses every note."
  Its options: A remove everything, behind the question (the one it
  would take); B keep the file aside; C no button, only point at Clear
  storage. The lead opened RFC020 on it, with the maintainer as
  required reviewer; it blocks this task.
- 2026-10-17 lead: the maintainer accepted RFC020 option b: Start over
  keeps both keys, removes the database and binds the account again,
  with the server address kept in a third secure-store entry. Written
  into the description; the plan is marked as option a's and needs
  re-preparing; ease 4 -> 3, ai_confidence 4 -> 3. Stays at backlog.
- 2026-10-18 re-prepared for RFC020 b against `efe947c0`. The plan
  changed shape: the engineering review's new phase cause and rebind
  command are dropped, because binding from the kept keys needs no
  server call; `start_over` binds the fresh database in the same core
  call, and the next start settles Enrolled as today.
- 2026-10-18 lead: the brief said RFC020 chose a; the preparer read the record (b) and prepared for b, which is right. Lead's decision, not reviewed: the revision on ADR-0008 (row 16, the address entry in secure storage) is drafted in the task under RFC020's accepted answer, which names the kept address, and is named in the result for the maintainer to read at the accept. Ready; needs a slot of its own, after B045's regeneration lands.

## Execution (slot agent2, branch fix/B176-start-over-when-notes-will-not-open, cut from c47e20b6)

Under a lead: the lead set `in-progress`, commits on the branch under
its permission, and runs `roady task review`; the device walk is not
required (row 17's host test is the evidence).

The plan's assumptions, checked against c47e20b6 before the first edit:

```yaml
StartStop.of maps every other CoreUnavailable to noCore, no Try again:
  held. start_screen.dart:65-69 (offersTryAgain false), 94-103
BridgeCoreClient keeps the refusal and sends nothing after it:
  held. bridge_core_client.dart:85-88, 191-197
KeepcloneApp built in main.dart, theme_mode_test, phase_route_test only:
  held (grep "KeepcloneApp("). Nothing reads its core but its build
CoreBindings implemented in core_bindings.dart and core_client_test only:
  held (grep "implements CoreBindings": GeneratedCoreBindings,
  _RecordingBindings, _HeldBindings). It has five members now, not
  three: removedByReturn and titleInsertion (B045, B056)
ShellSecrets implements SecureStore; runtime() is current-thread:
  held. secrets.rs:73, actor.rs:596-601
bind the only writer of server_base_url and the token outside put_back;
sign_out the only place both keys go:
  held (grep in keepclone-core/src)
server_base_url the meta row read only by opening_reads:
  held. enrolment.rs:587 is the one call of device::server_base_url
the settings id bind writes is settings_id(&keyring.id_key):
  held. enrolment.rs:407. "Nothing else is needed for Open's
  bootstrap" is a claim the facade test proves, not a reading
confirmStep the one yes-or-no question in lib/shared; no app->shared edge:
  held. lib/shared/confirm_step.dart; mobile/doc/slices/app/meta.yml
keepclone-wasm depends on keepclone-core:
  held. core/bindings/wasm/Cargo.toml:17
B045, B056 landed (the brief):
  held. api.rs has two #[frb(sync)] functions (removed_by_return,
  title_insertion); CoreClient has four members; the shared fake
  implements them. So the Boundary "CoreClient stays two members" reads
  "stays four members", and the rejected "third member" is a fifth
```

Baseline at c47e20b6: `cargo test --no-fail-fast` 1954 passed, 0
failed, 62 ignored, 108 binaries.

Where the work moved from the plan, and why:

```yaml
facade tests in tests/start_over.rs, not tests/enrolment.rs:
  start_over's claims need a Session, a FakeServer and a synced note,
  which session.rs's helpers carry and enrolment.rs's do not. The entry
  claims are in enrolment.rs as planned
a token the server refuses, in the facade test:
  the engine's FakeServer checks no token on its sync routes
  (revoke_token reaches only the account routes), so the claim is driven
  by every request answering 401, as session.rs's drop tests do
inside start_over the address is written before the settings id:
  the plan named no order. The settings id is what makes a database
  bound, so a write cut off between the two leaves an unbound database
  (the connect screen, keys kept) rather than one bound with no address,
  which Open would refuse NotEnrolled
start_over opens no database when there is nothing to bind:
  the files go and the next start creates the new one, as row 5 says
keepclone-storage StorageError gained FileSystem(io::Error); the core
maps it to StorageError::Database with the crate's text:
  a removal failure reaches the shell as CoreStartOverError Database,
  row 14 treats every kind alike, and the core's error grew no variant
CoreStartOverError Database also covers a start-over thread that could
not be spawned, could not build its runtime, or was lost:
  the plan's three kinds have no other place for them
the start-over thread's runtime is current-thread without drivers:
  it awaits only the store's Dart callbacks; no network, no timer
the noCore widget test ("offers nothing to press") now says which kinds
offer Start over: that claim changed on purpose (criterion 1); the
schemaAhead, deviceFull and journalModeRefused rows still offer nothing
files outside the forecast, edited because the change made them false:
  core/crates/keepclone-core/src/application/devices.rs (a comment on
  the current-flag fallback), core/doc/architecture.md (the account
  page's index line), core/doc/slices/bindings-flutter/bindings-flutter.md
  ("the six functions" was already stale; now uncounted),
  mobile/test/theme_mode_test.dart's keystore list of the core's names
```

Committed on the branch under the lead's permission: b26e362a (the
ADR-0008 revision) and 09c07164 (the change, Closes B176); the slot is
left detached at 09c07164. Nine mutations run and reverted, each caught
(50-result.md, Tests). No escalation: no assumption broke in a way the
Boundaries could not hold.

Rebase (lead): main moved to d1cc4349 (B163, a restore from an older
backup found by the log's identity). Rebased onto that hash: no file
conflicted. doc/security.md merged clean and contradicts nothing (the
restore paragraphs and the keychain paragraph are apart). doc/recovery.md
merged clean and was reconciled by hand in the start over section: what
is lost is what the server does not hold, which after a restore can
include notes only this phone could have sent back; a restore that signs
this phone out sends a start over to the connect screen. Folded into the
main commit, message kept. New tip 2c0296f1 (61f5442d is the ADR
revision). All gates rerun green, outputs B176-r2-*.

- 2026-10-18 lead: rebased clean onto 28dcc0ac by the lead (T105, test-only); tip 2c0296f1 (61f5442d the ADR-0008 revision); hashes in the log and result updated by the lead; the reviewer runs every gate at this tip.
- 2026-10-18 lead, review round 1: exit back (1 finding: doc/toolbox.md:1458 said the store shows two entries; there are three now. Nits: the tool/measure label, a long line in storage.md, sign-out tests named neither_entry). All four fixed by the lead in agent1 and amended, tip d725b9ed -> 2c0296f1 (the ADR commit 61f5442d unchanged); hashes in the log and result updated by the lead; the reviewer re-checks. Gates, nine mutations and the host test rerun by the reviewer; every check could run but the optional device walk.
- 2026-10-18 lead, review round 2: exit accept (0 findings) at 69a58407. Then rebased clean onto 8e50fdce by the lead (B234 landed; no shared file), tip 2c0296f1 (61f5442d the ADR-0008 revision); hashes updated by the lead; the reviewer reruns every suite at the new tip.
- 2026-10-18 lead: suites rerun at 2c0296f1 by the reviewer: core 1993 passed, 0 failed, 63 ignored; package 25; mobile 2333; start_over_test 1; regeneration twice unchanged. Accepted.
