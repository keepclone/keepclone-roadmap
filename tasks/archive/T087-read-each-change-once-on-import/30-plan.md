# T087 — plan

Prepared 2026-10-09 against main 40764c99, under a lead, without the
maintainer. Read from the code; nothing was built, run or measured.
Nothing a person sees changes but time. No message or binding change,
no migration, no ADR edit.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **A path changes only if its metadata read is at least 10% of what the person waits for on that path**, at its largest share over the marks measured. Below that, `document.md` says why the read stands, with the figure. | The keystroke row is read with a ±30% band (`doc/toolbox.md`); a few percent cannot be seen by any measurement the project keeps, and a second import path is code a reader has to trust. T084 landed a 3-6% saving only because it cost one moved line. | 5%; or land the shape wherever it removes anything. |
| V2 | **The shape, where a path crosses V1: `Document::merge_from(&mut self, other: &Self)`.** It exports what `other` holds that `self` lacks, as `export_delta` does, and imports it without `reaches_cut`. A default method on the trait (`import(export_delta(version))`), overridden by `LoroDocument`. | The bytes never leave the document crate, so no caller can pass a checkpoint through the unchecked path: the trust is in the signature, not in a caller's promise. A default keeps the trait implementable by any crate (ADR-0039 r6) and leaves the test fake `Recording` untouched. | `import_trusted(bytes)`: smaller, but a caller holding a pulled checkpoint could call it, and Loro would then park the checkpoint as pending instead of `BehindCut`. |
| V3 | **The pull keeps the cut check, whatever its figure.** `apply.rs` is not changed; `document.md` records the pull's figure. | A pulled row may be a checkpoint, and the only way to its mode short of the full read is Loro's header read by hand (bytes 20-22): a binary format this project does not own, which T084 rejected for the same reason. | Read the mode from the header, pinned by a test that turns red on a Loro upgrade that moves it. Covers every path, pull included. |
| V4 | **The metadata read is timed by a scratch probe in `keepclone-document`'s tests, run in release and deleted, never committed**, its recipe in `40-log.md`. | T084 did the same: `keepclone-core`, where the keystroke harness lives, does not depend on `loro`, and nothing else the project keeps can reach the read. The figures go into `document.md`. | A committed `#[ignore]`d measurement in `keepclone-document`: kept, but one more file to keep true for a read that may never change again. |
| V5 | **An account record's map keeps `import`** (`MapRecord`, `merge_edit` for settings, labels, devices). | A map is small; its metadata read is not what this task measured, and `cuts_where_this_record_starts` asks a different question (its trap, "A map record's cut is refused by the crate"). | Give `MapRecord` the same method. |
| V6 | **The arrived edit (`refresh_open_note`) is measured and decided with the keystroke**: one mechanism (V2) for both, landed if either crosses V1. | Both import updates this process just exported, into a document that holds history, through the same new method; two rules for one method would be two answers to one question. | Decide each on its own figure. |

## Held for the maintainer

None. No ADR is edited or contradicted: `cairn adr for` the paths
gives ADR-0038, 0039, 0040 for the document and the engine, and 0013,
0023, 0024 for `apply.rs`, which this plan does not change. V2 keeps
ADR-0039 r6 (the crate can be swapped behind the trait). Nobody sees a
change but time, and every shape here is a local code change.

## Analysis

```text
SD  where a document holding history reads a blob twice, at 40764c99

caller                          bytes from        reaches_cut     LoroDoc::import
for_editing, compacted (2nd)    self.doc export   meta: updates   parse again
merge_edit (keystroke)          edited.export     meta: updates   parse again
refresh_open_note               stored.export     meta: updates   parse again
apply::import (pull)            the server        meta: any mode  parse again
blank documents (every decode,  any               no read (T084)  parse once
  for_editing's 1st, fork)
```

- `Document::import` (`loro/document.rs:794-810`): commit, then
  `horizon::reaches_cut`, then `LoroDoc::import` with the error map.
- `reaches_cut` (`horizon.rs:77-86`): a blank document is `Some(true)`;
  otherwise `decode_import_blob_meta`, and any mode but
  `ShallowSnapshot` is `Some(true)`. **For an updates blob the read
  can only answer "readable" or "not"**, and `LoroDoc::import` makes
  the same envelope and decode checks and refuses unreadable bytes
  without applying anything (T084's plan, "What `LoroDoc::import`
  checks on its own"; `bytes_that_are_no_delta_are_refused_and_change_
  nothing`, row 10 of T084's table). So skipping it for updates this
  process exported loses no answer.
- `export_delta` (`loro/document.rs:749-755`) is always
  `ExportMode::updates`, never a snapshot.
- The read itself (`loro-internal-1.16.0` `fast_snapshot.rs:570-615`)
  builds a `LoroDoc::new()` and decodes every change: a fixed cost
  plus one per change. T084: 29-92 µs on a full 200-line note's
  updates over 0-1,600 keystrokes. Nothing is known for a one-keystroke
  delta.
- What the person waits for: a steady keystroke is 1.2-1.6 ms (B117,
  quoted in T085); a compacted reopen for editing 1.3-5.2 ms over
  400-1,600 keystrokes (T084's log). Google Keep opens a note and
  types with no visible wait, which is the bar; a share is what
  decides here, not an absolute figure.

## Implementation Strategy

**Measure first, then let V1 pick per path.** Three outcomes, each
fully specified:

1. **Nothing crosses V1** (accept): no code change. The trap
   "Loro's blob metadata is a decode of the blob" in
   `core/doc/architecture/document.md` gets, in place of its "A
   document holding history still reads the metadata" paragraph, each
   path's figure and share and why the read stands (below 10%; the
   pull, V3).
2. **The compacted reopen crosses**: a private helper in
   `loro/document.rs` holding `LoroDoc::import` and its error map,
   which `import` calls after its check and `for_editing`'s second
   import calls directly (its bytes are its own `ExportMode::updates`
   export). No public surface changes.
3. **The keystroke or the arrived edit crosses** (V6): V2's
   `Document::merge_from`, built on the same helper as outcome 2, and
   - `Session::merge_from(&mut self, other: &D)`, with `import`'s after
     steps (end the typing step on a body change, keep ticked items
     whole) shared, not copied;
   - `merge_edit` merges a note's `Edited::Note` through it, and a
     map's edit through `export_delta` + `import` as today. The
     dispatch sits in `engine.rs` or `records.rs`, the two files the
     model gate's third line exempts;
   - `refresh_open_note` calls `session.merge_from(&stored)`.
   Outcomes 2 and 3 can both hold; outcome 2's helper is then shared.

Whatever the outcome, the trap's paragraph is rewritten with the
figures, and a path that skips the read says so there, as a claim
heading if it is a new rule ("A document merges its own changes
without the cut check"), binding the files that call it.

**Rejected on the way:** the header read (V3); `import_trusted(bytes)`
(V2); checking the cut after the import, only when Loro reports
pending (a parked checkpoint is already in the document then, which
`Document::import`'s contract says never happens on a refusal); the
metadata read without its checksum (`decode_import_blob_meta(_, false)`,
the same decode); a Loro patch (AC).

## Measurement (step 1)

On the host, release, `--test-threads=1`, the load (`uptime`) read
beside each run, a run above load 8 repeated (T084's log shows a
guard failing at 16-18).

```yaml
the note: the 200-line note of keystroke_over_a_session.rs, built the
  same way in the probe (its :1261-1290: typed at one caret, stamps
  START_SECONDS + 200 + index / 7; compacted at START_SECONDS + 100,
  so every keystroke is after the root)
marks: 0, 400, 800, 1200, 1600 keystrokes (the AC needs 400 and 1600)
each figure: median of 50, the read and the operation interleaved
per mark:
  reopen:   the compacted row's from_local(..).for_editing(), whole;
            and decode_import_blob_meta of the bytes its second import
            takes (the updates since the root)
  keystroke: the kept copy in the editing form at N; one keystroke's
            delta (export_delta since the copy's version); its
            import, and the read of it
  arrived edit: a second peer's one-keystroke delta merged into the
            stored note; that stored note's updates since the
            session's version, imported into the session, and the
            read of them
  pull:     the same delta imported into the held note
            (from_local of the row), and the read of it
denominators (V1): reopen - the whole for_editing above; keystroke -
  the steady keystroke median of the toolbox row
  `keystroke_over_a_session`, run in the same session at the same
  marks; arrived edit - the refresh's import plus the stored note's
  export; pull - the held note's import
```

The table goes into `40-log.md` with the load, then the share per
path and which outcome V1 gives.

## Files to Modify

```yaml
always:
  core/doc/architecture/document.md: the trap "Loro's blob metadata is
    a decode of the blob": the non-blank paths' figures and, per path,
    the read standing or skipped
outcome 2:
  core/crates/keepclone-document/src/loro/document.rs: the helper;
    import and for_editing's second import call it
outcome 3 (adds to 2):
  core/crates/keepclone-document/src/document.rs: Document::merge_from,
    its doc (what it answers, what it skips, why only a document)
  core/crates/keepclone-document/src/loro/document.rs: the override
  core/crates/keepclone-document/src/session.rs: Session::merge_from
  core/crates/keepclone-sync/src/engine.rs: merge_edit's two lines
    (:1242-1243); the doc comment if it names the import
  core/crates/keepclone-sync/src/records.rs: only if the dispatch
    lives there
  core/crates/keepclone-core/src/account/notes.rs: refresh_open_note
    (:547-548)
  core/crates/keepclone-document/tests/sync_surface.rs,
    tests/session.rs: the claims below
  core/doc/architecture/document.md: the new trap, binding
    loro/document.rs, engine.rs and notes.rs
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`. Rebase onto whatever of B136 and B147 has
   landed.
2. Run the toolbox gate's three `awk` lines and `cargo test` once for
   the baseline.
3. Measure (above). Put the table, the shares and the outcome in
   `40-log.md`.
4. Outcome 1: write the doc paragraph; go to 8.
5. Outcomes 2/3: write the tests for the claims first; see the
   new-method ones fail to compile or fail at the base, the
   unchanged-answer ones green at the base.
6. Make the change of the outcome(s).
7. Measure again the paths changed; the before and after go in the
   log and the doc.
8. Run the product checks; write the result.

**Claims the tests must prove** (outcomes 2/3; the executor picks the
mutation that would turn each red):

- `merge_from` answers what `import(&other.export_delta(&self.version()))`
  answers, document state included, in each case it can reach: a new
  change (applied), nothing new (neither), a compacted `self` taking
  changes after its root (applied), a change behind `self`'s root
  (`BehindCheckpoint`, nothing applied), and an `other` that cannot
  export since `self`'s version (the export's error, nothing applied).
- `Session::merge_from` ends the typing step and keeps ticked items
  whole exactly as `Session::import` does for the same changes.
- `for_editing` of a compacted row still opens with the row's root,
  value, version and `updated_at`, still merges a delta from inside
  the horizon and still refuses one from behind the root
  (`tests/reopened_for_editing.rs`, unchanged and green).
- A keystroke's merge and an arrived edit answer as before: the
  existing `merge_edit`, B050 refusal and refresh tests unchanged and
  green; the kept copy still grows one piece per keystroke ("A note
  reopened for editing takes its history in as updates").
- The changed path makes no metadata read. No Loro hook counts a
  decode (T084's unit test says so), so this is shown by reading and
  by the second measurement.

## Boundaries

- **`Document::import`'s contract and answers do not change**, and
  nothing that holds bytes from outside the process stops calling it:
  `apply.rs` (`import`, `open_and_import`, `import_waiting`),
  `fork.rs`, `from_local`, `from_checkpoint`, `opened_over`.
- **`horizon::reaches_cut` and `map_record::cuts_where_this_record_
  starts` are not edited**, nor their unit tests: T084's order stands.
- **No Loro header bytes read by hand, no Loro patch**; Loro stays at
  1.16.0.
- **`apply.rs`, `store.rs`, `seal.rs`, `pass.rs`, `checked.rs` are not
  edited** (B147 is in review on them; V3).
- **In `merge_edit`, only the export-and-import lines change.** The
  `pending` refusal, the `!applied` return (B136's), `Kept` and
  `held_as` stay as they are.
- **`keepclone-core/tests/keystroke_over_a_session.rs` is not edited**
  (T085's arms); the probe is its own scratch file.
- **`MapRecord` and the map edits are not changed** (V5).
- **No public method on `RecordDocument` or `SyncSurface` beyond what
  outcome 3 needs**, and no string or `RecordType` variant naming a
  kind outside `header.rs`, `records.rs`, `engine.rs`: the model
  gate's three lines print nothing.
- No ADR, message, binding or migration change.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
# the model gate's three awk lines (doc/toolbox.md, the sync crate row)
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1          # step 3's denominator; again in step 7
```

Assumptions about the tree at 40764c99, checked before the first edit:

- `decode_import_blob_meta` is called only in `horizon.rs` and
  `map_record.rs` (and their unit tests).
- `Document` is implemented by `LoroDocument` and the test fake
  `Recording` (`tests/support/mod.rs`) only.
- The non-blank `import` callers are the four in the Analysis, plus
  `Session::import`'s one call inside the document crate.
- `export_delta` is `ExportMode::updates(since)` and nothing else.
- `refresh_open_note` reads `stored` from `engine.read_note` as a
  `LoroDocument` and imports `stored.export_delta(session version)`.
- `keepclone-core` has no `loro` dependency, dev or not.

## Shared with work in flight

```yaml
B136 (ready): engine.rs merge_edit (its !applied branch and doc
  comment; T087's two lines above it, outcome 3 only); notes.rs
  (its nothing_reached doc comment; T087's refresh_open_note,
  outcome 3 only). T087 rebases onto B136 if B136 lands first.
B147 (review): apply.rs, store.rs, seal.rs, pass.rs, checked.rs.
  T087 edits none; it re-reads apply.rs's line numbers after a rebase.
T085 (ready): keystroke_over_a_session.rs, storage.md. T087 edits
  neither; it reads the harness's figures. If T085 lands first, the
  harness's new arms are in the run, and T087 takes its figures.
B137 (in progress): bindings only. Nothing shared.
T115 (landed): the model gate stays empty (Boundaries).
```

## Risks

- **Load on the shared host moves the figures more than the read.**
  Shown by the load beside each run; a run above load 8 is repeated,
  and a share near 10% is measured twice before it decides.
- **A share near the threshold flips between runs.** Two runs at low
  load; the decision and both figures in the log.
- **The new method's export differs from today's** (another `since`,
  another mode), which would change what the kept copy holds and how
  many pieces it grows. Shown by the unchanged merge and piece-count
  tests.
- **A rebase onto B136 conflicts in `merge_edit`.** The two changes
  are on adjacent lines; B136's branch wins its lines.
