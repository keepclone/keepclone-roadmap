# Plan: U023, a move leaves the edited time and the undo alone

Prepared 2026-10-19 under the v2.1 lead, against `agent1` at
`4574eefc` (level with `main`). No maintainer in the session: every
open choice is a default below, open to veto. Line numbers are at
`4574eefc`.

**This plan is written on top of T112's plan, and T112 has not landed.**
T112 is being executed in another checkout. Every assumption that rests
on its work is listed under "What rests on T112", with the line of
T112's `30-plan.md` it rests on. The executor re-checks each against
T112's landing before the first edit; a broken one is a log line and,
if it moves the strategy, a stop.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | The edited time stays derived from the note's history, never stored: the newest change that is not a placement. A move commits the rank alone in a commit marked as a placement, stamped now like every write; `updated_at` steps past such commits. D8 in `document.md` says so | Every write path is right without remembering anything; two sides merge to the newer time by construction (the newest over both histories), which is ADR-0039's model sentence "the newest change but a change of rank, the max of both sides" (`0039…md:277-278`); T112 keeps `updated_at` derived (its V9) | (a) stamp a move with the note's older time: a few lines, but the change timestamps also decide where the horizon cuts (`loro/horizon.rs:28-46`), so a move stamped before the horizon falls behind it at once, and a device that synced before the drag gets its offline edit back as a conflict copy once a checkpoint is stored (ADR-0040 promises that only a device behind the horizon forks); (b) a stored edited time: every write path must write it, an undo takes it back with its step, and a last-writer-wins register keeps one side's time, not the newer one; it also reverses D8 ("not a register") |
| V2 | A placement is told by its commit message: a private label on the one commit that writes the rank, read from the change's metadata | Loro merges one peer's consecutive changes only with equal commit messages (`loro-internal-1.16.0/src/change.rs:268-283`), so a placement never merges with an edit and an edit in the same second keeps its own change; the label survives a checkpoint, its re-export and an updates import, and is readable on a checkpoint's root change (preparation probe); no change to T112's stored layout; a head is classified without reading its operations | Give the rank a Loro container of its own and classify a change by the containers it touched: decided by the data, not a label, but it changes T112's register layout and the baseline literals T112's tests captured, reads each head's operations on every `updated_at`, and a checkpoint's root change shows only its last operation's container (probe), so the root cannot be classified |
| V3 | A checkpoint's cut leaves out any placement that no kept change builds on: in `horizon::cut_before`, a frontier of the cut that is a placement shrinks its peer's run to before it, until no frontier is one. The edited time is then exact after a cut, and the walk never has to classify the cut's root | Without it, a note whose last change before the horizon was a move reads that move's time after a cut, and devices that cut and devices that did not disagree. Keeping those moves keeps only rank writes (no note content) a little longer; `document.md:2078-2080` already says the cut may sit further back than the horizon, never nearer | Accept it: at the cut root take the root's time, and document the case as a trap (a note not edited for 90 days, moved before the horizon, reads the move's time) |
| V4 | A rank written into an open note is one commit outside undo, as the trash stamp is (`session.rs:454-474`): a session method commits what is pending as the person's step, writes the rank, and commits it marked as a placement. It leaves the pending toggle, the armed edit and the typing step alone; Loro splits an open typing group at that commit, as at a trash stamp | The maintainer's undo answer (ADR-0039 r22); one pattern already proven twice (`strip_labels`, `write_trash_stamp`) | none recorded; keeping it on the undo stack is what r22 rejects |
| V5 | A `MoveNote` naming neither neighbour answers `Done` and writes nothing, after the existing check that the note is held. The `MoveNote` doc in `messages.rs` gains one sentence saying so (it is regenerated anyway, V6) | The doc already reads `None` on either side as the end of the order (`messages.rs:125-130`), so both ends is a valid request and the note already stands between them; minting `"n"` puts it mid-account | Refuse it as `Internal` (a shell defect); or leave the doc as it is |
| V6 | The doc of `Note.updated_at` (`messages.rs:2187`, copied to `messages.dart:1842`) is rewritten to say a move does not count; the Flutter binding is regenerated; no type, field or variant changes | "The newest change's Unix seconds" is untrue once a move is a change that does not count; a confidently wrong doc is worse than none | Leave `messages.rs` alone: no regeneration and no serial slot, at the cost of a doc that says the opposite of the rule |
| V7 | Trash and restore keep moving the edited time | Not asked on 2026-10-03; the description says they keep what they do today | Treat them as placements |
| V8 | ADR-0039: `built_note` loses "a change of place still moves the edited time and is an undo step in an open note (r22, U023)", and `built` becomes `full` only if nothing else is left unbuilt (the browser's shell F099 is, so it stays `partial`). No revision entry: r22, the 2026-10-03 entry and the model sentence already state the target; how it is kept is a crate decision and lives in D8 | ADRs record the target; a build-status edit is not a decision change | A dated revision entry naming the derivation |

## Open, with a signal (not defaulted)

- **Keep and pin or archive.** The lead's brief says a pin and an
  archive leave Keep's edited time alone. ADR-0039 r22 is the
  maintainer's preference, recorded 2026-10-03 "not checked on Keep",
  that pin, archive, colour and labels move it. A preference claim is
  the maintainer's to change (`doc/adr/00-RULES.md`, "What an agent
  may change"). This plan builds r22 as recorded. If the maintainer
  changes it, one criterion flips and the facade's register writes
  (`application.rs` SetPinned/SetArchived) join the placement path:
  a change of U023's scope, not of its approach.
- **The binding's serial slot.** V6 and V5 change doc comments in
  `messages.rs`, which is a regeneration of the generated halves
  (`core/doc/architecture/bindings.md:401-413`, `:1078-1098`). The
  task needs the one-at-a-time slot for that; T112 does not take it
  (its plan, "Does it reach the core's messages or the binding": no).

## Does it reach the core's messages or the binding

Yes, doc comments only (V5, V6): `Note.updated_at` and `MoveNote` in
`core/crates/keepclone-core/src/application/messages.rs`. No type,
field, variant or `api.rs` change. Regenerate with the toolbox row
(`doc/toolbox.md:757-777`) and commit what it writes; the Dart side
keeps `updatedAt: int?`, and no hand-written Dart changes.

## Analysis

```yaml
the edited time today:
  loro/document.rs:540-547   updated_at: max timestamp over the oplog
                             frontier's changes
  loro/document.rs:362-371   set_record_timestamp(false), merge
                             interval 0: every commit carries the
                             caller's stamp
  loro/document.rs:43-47, 98-116, 764-771
                             the stamp carried to the next commit;
                             commit_outside_undo = origin OUTSIDE_UNDO
                             (:33), excluded from undo (:972-977)
  document.rs:147-148        trait doc: "the newest change's timestamp"
  model.rs:732               Note.updated_at: Option<Timestamp>
  session.rs:682-687         drawn(): an undo press compares notes
                             without updated_at
readers of the edited time:
  application/views.rs:337-345   the Last edited sort
  application/editor.rs:1032     Note.updated_at to the shell
  keepclone-sync note_index.rs:294, 341, 683-686  stored beside the entry
  keepclone-sync blobs.rs:580-592  the order pictures download in
  playground/src/lib.rs:164
a move today:
  account/notes.rs:867-891   move_note: holds-checks, then Placing
  account/notes.rs:1131-1150 move_between; (None, None) reaches
                             write_rank_between(None, None) -> "n"
  account/notes.rs:1313-1336 write_rank: session.stamp_commits_at(now)
                             then the register write as an undo step,
                             or the stored note stamped now
  account/notes.rs:1389-1404 apply_to_note's doc: the trash stamp is
                             the one write outside undo
the horizon:
  loro/horizon.rs:18-46      cut_before: per peer, the run of changes
                             stamped before the horizon, closed under
                             dependencies
  loro/document.rs:862       its only caller, export_checkpoint_at
                             (notes; a map record cuts elsewhere)
  keepclone-sync seal.rs:309, compact.rs:36-77  where it is used
Loro 1.16.0 (read and probed in preparation):
  change.rs:268-283          merge needs the same peer, consecutive,
                             timestamp within the interval (0 here:
                             equal) and an equal commit message
  txn.rs:453-456, oplog.rs:762-767
                             a commit's timestamp is the larger of the
                             caller's and the newest at its frontiers
  probe                      a commit message is kept through a
                             shallow snapshot, its re-export and an
                             updates import; a checkpoint's root
                             change reads with its timestamp and
                             message, its containers reduced to its
                             last operation
the shell:
  mobile card_drag.dart:125, 186-199  a drop in a section of one card
                             is no move, so no drop names neither
                             neighbour today
  mobile editor_bottom_bar.dart:217-225  "Edited ..." from updatedTime
```

**Why the walk gives the newest edit.** Timestamps ascend along
history (Loro clamps a commit to its frontier's newest). From each
frontier change, step past placements to the first change that is not
one; any edit deeper on that path is older. The max over those firsts
is the newest edit over the whole history, and over two merged
histories it is the newer side's.

**Why the walk can stop at the cut root.** With V3 the cut's frontier
holds no placement, so the root change is an edit or the start, and
its timestamp is exact.

## Implementation Strategy

**The placement commit** (document crate). The trait gains one write
that places the note: it commits what is pending, writes the rank if
the note does not already read it (T112's typed skip), and commits that
write alone, outside undo, with the placement label. It says whether
it wrote. The label is a private constant beside `OUTSIDE_UNDO`. The
session gains the matching method, modeled on `write_trash_stamp`.
Names are the executor's.

**The edited time** (`LoroDocument::updated_at`). The walk above, with
a visited set so a diamond is read once; at the history's start or the
cut root it takes that change's time. `None` for a document with no
change, as today.

**The cut** (`horizon::cut_before`). After the closure, while a
frontier of the cut is a held placement (above the document's own
shallow root), shrink that peer's run to before it. A frontier change
has no dependant inside the cut, so the closure still holds.

**The core** (`account/notes.rs`). `Placing::write_rank` calls the
placement write on the session when the note is open, else on the
stored note, both stamped now as today; it writes the record when the
write wrote. `move_between` returns before reading any rank when
neither neighbour is named. `apply_to_note`'s doc names the rank as the
second write outside undo.

**The messages** (V5, V6): two doc comments, then the regeneration.

Rejected on the way: the older stamp and the stored register (V1);
the rank in its own container (V2); routing the typed rank write
through the generic field write with a flag, which would leave a
second, unmarked way to move a note.

## Files to Modify

```yaml
keepclone-document:
  src/document.rs:          the placement write on the trait; the
                            updated_at doc
  src/loro/document.rs:     the label, the placement commit, the walk
  src/loro/horizon.rs:      the cut leaves out placement frontiers (V3)
  src/session.rs:           the session's placement write (V4)
  tests/support/mod.rs:474, tests/hide_untick_paste_in_one_read.rs
  (the two test doubles at about :178 and :270):
                            forward the new trait method
  tests/*:                  the claims below
keepclone-core:
  src/account/notes.rs:     write_rank; move_between with no
                            neighbour; apply_to_note's doc
  src/application/messages.rs:  two doc comments (V5, V6)
  tests/*:                  the claims below
generated (by the toolbox row, never by hand):
  core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/**
docs:
  core/doc/architecture/document.md:   model :64; config :393; the
    merge trap :400-415 (equal commit messages); the cut :2075-2081;
    D8 :2589 (prep, open to veto); the trap on writes kept out of undo
    (:1563) names the placement; "Title, registers, sets" (:1357, as
    T112 leaves it) names the placement write; a new trap, below
  core/doc/architecture/application-api.md:  :195-196 (no undo step);
    the twins sentence T112 moves (rewritten); MoveNote naming neither
  doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md:  built_note (V8)
```

The new trap, a heading stating the claim on `document.md`, binding
`loro/document.rs`, `loro/horizon.rs` and `account/notes.rs`: **a
change's timestamp is also where the horizon cuts**, so a placement is
stamped when it was made and the edited time steps past it; stamping
it with the note's older time would put it behind the horizon at once.

## Task Checklist

1. Check "What rests on T112" against T112's landing, then the tree
   assumptions below. Stop and log if T1, T2 or T4 broke.
2. Document crate: the placement commit, the session method, the walk,
   the cut; its tests green.
3. Core: `write_rank`, the no-neighbour move, the doc; its tests green.
4. `messages.rs` doc comments, then regenerate (needs the serial slot).
5. Docs, in the same change (Files to Modify).
6. Before the result: the gates; name in `50-result.md` whether a shell
   can send a move naming neither neighbour, and the ADR-0039 edit for
   the maintainer to read at the accept.

## Claims the tests must prove

- A move between two notes, and a twin re-rank, leave every moved
  note's `updated_at` as it was; a Last edited view reads the same
  order before and after the drop.
- On a second device that pulls the move, the note's `updated_at` is
  unchanged; with an edit made concurrently on the other side, both
  devices read the edit's time.
- An edit in the same second right after a move, and one right before
  it, give the note that second as its `updated_at`.
- Pin, archive, colour, a label added and removed, trash and restore
  each still move `updated_at` (one table test is enough).
- A note open during a drop: its `can_undo` and `can_redo` read as
  before the drop; an Undo after the drop takes the step made before
  it and the card stays where it was dropped in the manual order; the
  same for a twin re-ranked while open.
- A note last edited before the horizon and moved after it, and one
  moved before the horizon with no edit since: after a cut at the
  horizon (checkpoint and compaction), `updated_at` reads the edit's
  time.
- A delta written against the version before a move still merges into
  a checkpoint cut after that move (the horizon is not moved nearer).
- A `MoveNote` naming neither neighbour, over several ranked notes,
  answers `Done`, writes no record and leaves every rank as it was; one
  naming a note this device does not hold is still refused.
- A note never written reads `updated_at` `None`; a new note and a
  conflict copy read the time they were made.

## Boundaries

- No stored edited time: no field on `Note`, no register, and
  `Note.updated_at` stays `Option<Timestamp>` (T112 V9).
- Every commit keeps the caller's clock: a placement is stamped now,
  never older. The horizon depends on it (V1).
- The rank's stored layout is T112's and stays (V2). `create_note`'s
  and `mark_as_copy`'s rank writes stay inside their creating commits,
  unmarked: making a note or a copy is an edit.
- Checklist line ranks and their drag (`editor/ranks.rs`, the line
  attribute `placement`, `Session::drag`): untouched. A drag inside a
  note changes what it holds and is an edit.
- `messages.rs`: the two doc comments only. `api.rs`, `mobile/**`
  outside the regenerated package, and `frontend/**`: untouched.
- The sort code in `views.rs`: untouched; it reads `updated_at`.
- Pin, archive, colour, labels, trash and restore: written and stamped
  as today (r22, V7).
- Map records' cuts (`map_record.rs`) and the account records:
  untouched; the cut rule is the note's.
- The undo of every other write, and `drawn()`'s comparison: unchanged.
- ADR-0039: `built_note` only (V8). ADR-0015 and ADR-0040: untouched.

## What rests on T112

Each line is an assumption about T112's landing, with the line of its
`30-plan.md` (at the lead's 2026-10-18 re-preparation) it rests on.

```yaml
T1: every note has a required Rank; Neighbour::Unplaced, the unplaced
    run and rank_in's None are gone; rank_of(None) is the end
    ("What the next tasks get" :432-433; Files :299-302)
T2: every rank write after a note's creation is in
    Placing::write_rank (Boundaries :409-410; :433)
T3: write_rank still stamps now and writes through the open session,
    else the stored note (Boundaries :405-407)
T4: updated_at and Document::updated_at stay derived and Option
    (V9 :36; Boundaries :408)
T5: the rank is written by a typed write carrying a Rank
    (Implementation Strategy :188-193), and the editor skips a write
    the note already reads as (V1 :28), so a move to the rank the note
    has writes nothing
T6: a new note gets its rank in its creating commit, LoroDocument::new
    (peer, at, rank), and a copy in mark_as_copy's one commit
    (V10 :37; Boundaries :418-419)
T7: application-api.md's "a placement counts as an edit" keeps its
    twins half, moved into the twins paragraph, for U023 to rewrite
    (Checklist step 6 :343-345; :434-435)
T8: ADR-0039's model block keeps the updated_at sentence
    (Implementation Strategy :247-248)
T9: messages.rs is untouched by T112 (:43-57), so U023's doc comments
    are the only messages change in flight between the two
T10: NoteOperation::SetMeta becomes a typed variant used by two test
    callers (V11 :38); if a test can write a rank through it, that is
    a test path, not a move, and stays as it is
T11: T112's baseline tests compare what a move stores (its 40-log,
    checklist step 2); a move now commits outside undo with a label,
    so a literal there may change: name the difference in a test, as
    T112 did
```

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build -p keepclone-flutter
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd core && wasm-pack test --node crates/keepclone-document --test text_changes
(cd core && wasm-pack build playground --release --target web --out-dir www/pkg)
python3 -m http.server 8765 --bind 127.0.0.1 --directory core/playground/www
node core/playground/driver/scenarios.mjs http://127.0.0.1:8765/
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
find core/bindings/flutter/src/frb_generated.rs \
  mobile/packages/keepclone_core/lib/src/rust -type f -exec md5sum {} +
cd mobile && fvm flutter analyze
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

The live line runs against a backend of one's own
(`backend/README.md`), never the machine-wide stack.

Assumptions about the tree at `4574eefc`, to check before the first
edit:

- Outside note creation, the rank is written only by `write_rank`
  (`account/notes.rs:1313-1336`); creation writes it in `create_note`
  (`:279`) and `copy.rs:31`; tests write it at
  `tests/support/two_devices.rs:538`, `tests/live_convergence.rs:167`
  and `keepclone-sync/src/note_index.rs:891`.
- `updated_at` has one implementation (`loro/document.rs:540-547`);
  its readers are the ones the Analysis lists.
- The document is configured with no recorded timestamp and a merge
  interval of 0 (`loro/document.rs:362-371`).
- `cut_before` has one caller, `export_checkpoint_at`
  (`loro/document.rs:862`), and a map record never reaches it.
- `write_trash_stamp` (`session.rs:454-474`) is the pattern V4 copies,
  and a commit with the `OUTSIDE_UNDO` origin is no undo step
  (`loro/document.rs:972-977`).
- No test at `4574eefc` asserts that a drop moves `updated_at` or adds
  an undo step to an open note; the move in
  `tests/application_view_follows.rs:357` checks that views follow,
  which stays true.
- `messages.rs:2187` and `messages.dart:1842` say "The newest change's
  Unix seconds"; `application-api.md:195-196` says a re-ranked open
  note takes one undo step; ADR-0039's `built_note` (`:8-16`) names
  this task as unbuilt; ADR-0015 `:146-148` already says a rank write
  leaves the edited time alone.
- The mobile list sends no move from a section of one card
  (`card_drag.dart:125`, `:191-199`).
- Loro is `=1.16.0` (D1); the merge rule and the commit's timestamp
  are as the Analysis quotes.

## Risks

- **T112 lands differently.** T1, T2 or T4 broken changes where the
  placement write goes. Shows as: a rank write outside `write_rank`,
  or an `updated_at` that is no longer derived. Stop and log.
- **A pending write committed under the label.** If the placement
  commit takes in a write that was pending, an edit is read as a move
  and the edited time hides it. Shows as: the same-second claim
  failing, or a label on a change with more than the rank.
- **The label carried to the next commit.** Loro may keep a message
  for the next transaction. Shows as: an edit after a move not moving
  `updated_at`.
- **The walk's cost.** `updated_at` is read on every note build. A
  note moved many times since its last edit walks those moves. Shows
  as: `keystroke_over_a_session.rs` or the list measurement slower.
- **The cut keeps more than intended.** A shrink that is not of a
  frontier would open other changes. Shows as: a cut that keeps a
  deleted line's history (an existing compaction test failing).
- **The serial slot.** The regeneration conflicts with another task
  touching `messages.rs`. Shows as: a conflict in the generated files;
  regenerate on top, never merge them by hand.
- **Other tasks in the same files.** `account/notes.rs` and
  `document.md` are named by B241, F155, T119, U014 and B238 (all
  backlog at `4574eefc`). Shows as: a conflict on rebase.
