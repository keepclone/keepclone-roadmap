# Plan — B090

## Analysis

- `Account::purge_label` (`keepclone-core/src/account/labels.rs`) strips
  `carried` once: stored notes by `editor::remove_labels`, open ones by
  `Session::strip_labels` (outside undo). Keys it never observed stay.
- `keep_labels` (sync crate) repairs the labels record; no note.
- `sync_pass` / `bootstrap` / `flush_on_exit` (`account.rs`) run the
  engine, then `refresh_open_notes`. An open note is written through
  its session, never its stored copy (one peer id, two documents).
- `set_note_label` and `NoteOperation::AddLabel` (`account/notes.rs`)
  write any id given; `Labels::purged_among` (B082) answers which
  carried ids end at a purge, alias chains included, unknown ids not.

## Implementation Strategy

After every engine run the account sweeps, right after
`refresh_open_notes`: `purged_among(note.labels())`, stripped when
non-empty. **Which notes it reads is the lead's flip of the default
below**: every note only when the pull changed the purged set (an id
whose chain ends at a purge now that did not before the engine ran,
which also catches an alias write landing a chain on a purge and a
purge under a losing labels record); otherwise only the notes the
pull received (an engine received-ids set beside `reset_records`);
none when nothing is purged. Stored notes are written in one engine
write, open notes through `strip_labels`. A note with nothing to strip
is not written. The add paths write nothing for an id `purged_among`
names.

Rejected: (B) drop on the next write — ADR-0018's rejected hook, and
an untouched note keeps the id. (C) accept — leaves ADR-0018 and
`LabelEntry::Purged`'s doc untrue. A sweep in `keep_account_records`
cannot reach an open session. An engine received-ids set alone loses
its trigger across a failed pass; beside the purged-set comparison it
only has to catch a note that arrives carrying a purged id, and the
residual is under Risks.

## Open to veto

| Default | Alternative |
| --- | --- |
| (A) re-strip after a pull | (C) accept; ADR-0018 records the limit |
| ~~sweep all notes on any receipt~~ (flipped by the lead) | only received notes + all on a purge — taken |
| add of a known-purged id writes nothing | write it, strip at next pull |
| alias under a purge: covered by the chain | out of scope |
| ADR-0018: body + dated revision | leave ADR, document.md only |

## Files to Modify

- `keepclone-core/src/account/labels.rs` — the sweep (one helper;
  `purge_label` may share its note loop, its behaviour unchanged).
- `keepclone-core/src/account.rs` — call it after the three engine runs,
  beside `refresh_open_notes`.
- `keepclone-core/src/account/notes.rs` — the known-purged add guard on
  `set_note_label` and `NoteOperation::AddLabel`.
- `core/doc/architecture/document.md` — a heading and trap under the
  purge text: a concurrent add is stripped after the pull.
- `doc/adr/0018-records-on-the-wire.md` — "Deleting a label" says the
  strip reaches a key put on concurrently; a 2026-09-23 revision line.
- `keepclone-sync/src/engine.rs`, `pass.rs` — the received-ids set and
  `take_received_records`, beside `reset_records` (added by the flip).
- `core/doc/architecture/application-api.md` — the pull strip and the
  add guard under "Labels", and a sentence under "The events".

## Task Checklist

- [ ] Baseline: gates green at c8a1578; the tests below written, each red.
- [ ] Sweep helper; wired after `sync_pass`, `bootstrap`, `flush_on_exit`.
- [ ] Open notes stripped via the session, outside undo, as `purge_label`.
- [ ] Add guard on both add paths.
- [ ] Each load-bearing test red under its mutation, green restored.
- [ ] document.md, ADR-0018; `cairn context` on the touched files names
      the new trap.

## Load-bearing tests (TwoDevices, through `Command`)

| Claim (test) | Mutation a reviewer repeats |
| --- | --- |
| A adds L to a note while B purges L; after both pass until quiet, neither device's note carries an id of L | the sweep call removed |
| A undoes a `RemoveLabel` of L on an open note while B purges L; after sync, neither carries L; A's next undo does not bring it back | open-session branch of the sweep removed |
| Laptop aliases X into S; phone purges S before pulling that; a note carrying X ends with X on neither device | `ends_at_purge` reads the id's own entry, no chain walk |
| An id no labels record here knows stays on the note after a sweep | `purged_among` → `resolve(id).is_none()` |
| Once converged, one more pass on each device sends nothing | the sweep rewrites the labels of a note it reads (every key off, the live ids back); "writes a note even when nothing was stripped" is absorbed by the engine (40-log.md) |
| `AddLabel` of a label purged here (view drawn before the pull) leaves the note unchanged | the guard removed |

## Boundaries

- Core only; no message, binding or shell change.
- `keep_labels`, `repair_purged`, `collapse_duplicate_names`: untouched.
- `purged_among` / `chain_end` semantics: unchanged (B082's tests pin).
- B082's strip after undo/redo in `edit_note`: unchanged.
- Never commit an open note's stored copy; never strip inside undo.
- No sweep on a local write of the user's (ADR-0018's rejected hook).
- `refresh_open_notes`' order and error path: B089 (in progress) owns
  them. Put the sweep right after it, and the two move together.

## Definition of done

Sources touched first; `CARGO_TARGET_DIR={keepclone}/keepclone/core/target`.

```sh
cd core && cargo fmt --check                                # clean
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # all ok
git status --porcelain core/bindings/flutter mobile/packages  # nothing
```

## Risks

- Cost: a pull that purges something decodes every note once more
  (T027's cost, as a list redraw pays it); any other pass decodes only
  the notes it received, and none when nothing is purged.
- Self-healing is narrower than the wider sweep gave. A sweep lost to
  a failed strip (or refresh) or a kill between the pull and the strip
  is not redone for a note no later pull brings: by then the purge is
  one there was. A purge that arrives is what needs the every-note
  sweep; a note that arrives carrying a purged id is caught by the
  received-notes check on the device holding the purge. So the key
  stays only where every device holding both missed its strip.
- B089 reshapes the same three call sites; whichever lands second
  rebases, with the sweep kept beside the refresh.
- The alias test races the collapse (B082's log): the alias write must
  be sealed on the laptop and not yet pulled by the phone when it
  purges, then reach it. The test pins that order, or it is flaky.
