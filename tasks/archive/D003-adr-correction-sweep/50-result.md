# Commit

```
doc: correct four ADR statements that no longer hold

ADR-0003 still told readers that passwords use BCrypt, though ADR-0019
removed passwords entirely. ADR-0018's body still specified the settings
record id as HKDF(master_key, "settings") while ADR-0020, encryption.md and
record_ids.dart all key it off id_key. The index rendered ADR-0017's status
struck through, which reads as the supersession itself being withdrawn. And
ADR-0013's 7-day trash window contradicted prototype.md's 30-day bin, while
both ADR-0013 and architecture.md called the window a client setting when it
is a constructor argument no caller overrides.

Corrects each toward the decision already on record. No decision changes.
```

# Summary

Four stale statements across the ADRs and the docs that describe them, fixed
in one pass. Every correction moves a sentence toward something ADR-0019,
ADR-0020 or ADR-0018's own revisions already settled, so no ADR gained a
decision and none gained a revision entry. Documentation only — no source
file changed.

# Changes

`doc/adr/0003-opaque-per-device-tokens.md`

- Deleted "Passwords, which *are* guessable, use BCrypt." Passwords have not
  existed since ADR-0019. The paragraph keeps the SHA-256-not-BCrypt
  reasoning, which is still live for tokens and keys, and its 2026-08-02
  revision already records that the
  defences a guessable secret required went with the password.

`doc/adr/0018-records-on-the-wire.md`

- Body: `HKDF(master_key, "settings")` → `HKDF(id_key, "settings")`, with a
  sentence naming `id_key` as the account's own, generated once and never
  rotated (ADR-0020), and why that matters: the account's entry point does
  not move when the encryption key does.
- 2026-08-02 revision: "as written here" → "as originally specified",
  matching ADR-0020:48's phrasing for the same sentence. After the body edit
  "here" pointed at text that no longer exists.
- 2026-08-01 revision: "is implemented as specified" → "as this decision
  then specified, is implemented". It stays a dated record of the day the
  body did say master key, without claiming the current body says it.

`doc/adr/README.md`

- ADR-0017's Status cell: `~~Superseded by 0018~~` → `Superseded by
  [0018](…)`, a plain cell with a working link, in the style of every other
  status in the table. ADR-0017's own header already rendered it that way;
  only the index struck it, and struck text reads as retracted.

`doc/adr/0013-deletion-via-tombstone-and-purge.md`

- "The trash period is client-side metadata, so it is a setting; it defaults
  to Keep's 7 days" → the period is client-side metadata *because the server
  never learns when a note is due to be purged*, it is Keep's 7 days, and
  today it is a constant — the `Duration(days: 7)` `SyncEngine` takes as a
  constructor argument. It is shaped to become a user-visible setting in the
  settings record, and is not one until a settings screen exists.

`doc/architecture.md`

- "trash window (default 7 days, a client setting)" → "(7 days, a
  client-side constant until there is a settings screen to change it)".

`doc/prototype.md`

- "Trash / soft-delete (30-day bin)" → "(7-day bin, Keep's window)". Keep
  deletes trashed notes after 7 days; 30 days is Drive's bin, not Keep's,
  and 7 is what the client actually implements.

# Tests

None run, and none apply: no source, test or build file was touched.
`git diff --stat` limits the change to `doc/`. The one behavioural claim
these edits make — that the trash window is 7 days in the running client —
was checked against `frontend/lib/sync/domain/sync_engine.dart:20` and
`frontend/lib/app.dart:151`, which constructs `SyncEngine` without passing
`trashRetention`.

# Documentation

The whole change is documentation. Verification that nothing was left
half-corrected, by grep:

- No live claim that passwords use BCrypt. `ADR-0019:21` still names BCrypt
  as a cost the password *used to* impose — that is the reasoning for
  removing it and stays. `OpaqueSecrets.kt:18` says "not BCrypt" for the
  same full-entropy reason, with no password claim attached.
- `HKDF(master_key, …)` now appears only inside dated revision entries in
  ADR-0018 and ADR-0020, both of which describe it as what was originally
  specified. Every live rendering — `security.md:82,109`,
  `encryption.md:185`, `architecture.md:116`, `record_ids.dart:11` — was
  already `id_key` and is untouched.
- `~~` no longer appears anywhere in `doc/adr/`.
- No 30-day trash window outside `doc/history/prototype-v1.md`, which is a
  frozen snapshot of the earlier prototype doc and is left as the record of
  what it said.
- Fixed working of **F025 (settings screen, v4)** to point to the proper
  rewordings.

ADRs whose reasoning these changes touch, checked and needing no edit:

- **ADR-0019** — already carries the removal of passwords, which is what
  makes the ADR-0003 sentence stale.
- **ADR-0020** — already specifies `id_key` and already describes the
  master-key form as the original one.
- **ADR-0017** — its own header already renders the supersession plainly;
  only the index disagreed.
- **ADR-0016** — names the snapshot cadence "a future setting", the same
  construction ADR-0013 used. Left alone: it says *future*, so unlike
  ADR-0013 it is not claiming something exists that does not.
- **ADR-0018** — the settings record is where a trash-window setting would
  live; that stays true and unchanged.

# Follow-up

- None
