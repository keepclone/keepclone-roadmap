# Plan

## Open to veto

Closed by default under a lead; the maintainer may overturn any row.

```yaml
- question: fix it, or deprecate it as too small to matter?
  default: fix it
  why: >-
    The fault is real at 12fc8927 (pass.rs:428-430, engine.rs:871-880)
    and no task touched it. The cost to the person is small — rarely,
    one pass (5 s in the foreground) of delay for a note being typed —
    but the fix is one parameter and a test, and a step that brings a
    record due and then skips it contradicts what the step is for.
  alternative: >-
    Fold it into T031 (small faults across the core), which already
    rewrites the doc comment of the same function (S12). That is a
    re-scope of a ready task; the lead's call, not this preparation's.

- question: which shape does the fix take?
  default: seal_open_records takes the pass's `now` as a parameter
  why: >-
    One reading serves both step 7 and step 8, so `due_at <= now` holds
    for every record step 7 writes, whatever the clock does.
  rejected: >-
    Reading `now` after `seal_open_records()` in pass.rs. It keeps two
    readings; a clock set back between them (a network time correction)
    skips the note the same way.

- question: where does the test live, and how does its clock move?
  default: >-
    tests/cadence.rs in keepclone-sync ("when an edit leaves the
    device"), driving a whole sync pass through the test `Device`, with
    the crate's test `ManualClock` able to advance on every reading.
  why: >-
    `Device` and `Engine` in tests/support/mod.rs are typed to
    `ManualClock`; making them generic over `Clock` touches every
    helper. A mode on the shared clock keeps all 19 existing users as
    they are. A unit test calling `seal_open_records` and `seal_owed`
    directly would test internals rather than the pass.

- question: which doc says which reading step 7 uses?
  default: >-
    core/doc/architecture/application-api.md, the trap "Every pass seals
    the note an editor holds open" — it binds pass.rs and engine.rs, so
    `cairn context` hands it to the next person changing either. One or
    two sentences; the step table in sync.md stays as it is (still true).
```

## Analysis

What a sync pass does today, after the refetch (`pass.rs`, `refetched`):

```text
pass.rs:427  keep_account_records()          step 6
pass.rs:428  now = clock.now_millis()        reading A
pass.rs:429  seal_open_records()             step 7
engine.rs:872    now = clock.now_millis()    reading B (B >= A on a clock
                                             that does not go back)
engine.rs:876    bring_due_forward(db, id, B) due_at := B where due_at > B
pass.rs:430  seal_owed(Some(A), Allowed)     step 8
seal.rs:61       records_owing(db, A)        due_at <= A   (store.rs:191)
pass.rs:432  plan.sealed_at = Some(A)
```

When B > A, an open record whose edit was due after B gets `due_at = B`,
fails `B <= A`, and is not sealed. The next pass seals it (its reading is
later than B). Nothing is lost; `owes_edits()` (engine.rs:1278, no time
bound on purpose) keeps the status honest meanwhile.

Other writers of `due_at` in a pass do not have this fault on a clock
that does not go back: the pull's rebuild (`rebuild.rs:52`) and fork
copy (`fork.rs:191`) use `Reader::now_millis`, read before reading A.
`close()` (engine.rs:850-856) has no filter after it in the same call.
`seal_owed` reads the clock once more for the checkpoint horizon
(seal.rs:49); that reading decides where a cut falls, not which records
are sealed, and a millisecond there moves nothing.

The only caller of `seal_open_records` is pass.rs:429.

Tests: every existing test of the open-record step advances a
`ManualClock` past the cadence before the pass (for example
`application_editor.rs:120`, `notes.rs:199-203`), or has a clock that
answers every read the same, so none can see the fault.

## Implementation Strategy

1. Give `seal_open_records` a `now: i64` parameter and drop its own
   clock read; pass.rs:429 passes the `now` it read at :428. Its doc
   comment says the reading is the pass's, the same one the seal
   filters by.
2. Give the sync crate's test `ManualClock` a way to advance by a fixed
   step on every reading, shared by every clone like the time itself.
   The default stays a clock that answers every read the same.
3. Add one test in `tests/cadence.rs`: a note opened and edited, a
   sync pass with the clock moving on every reading and less than the
   cadence in all, and the edit is on the server after that one pass.
   It must fail on the tree before step 1.
4. Add the claim to the application-api.md trap: step 7 brings records
   due to the pass's own reading, the one step 8 filters by, so a
   record step 7 brings due is sealed by the same pass.

Rejected on the way:

- Reading the clock after step 7 (see "Open to veto").
- Making `bring_due_forward` set `due_at` to something earlier, such as
  0 or `i64::MIN`: it would change what `due_at` means and order
  `records_owing` (`ORDER BY due_at`) differently from the other dues.
- Generalising the test `Device` over `Clock`.

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:
  seal_open_records takes `now`; its doc comment names the reading
core/crates/keepclone-sync/src/pass.rs:
  refetched passes its `now` to seal_open_records
core/crates/keepclone-sync/tests/support/mod.rs:
  ManualClock can advance on every reading
core/crates/keepclone-sync/tests/cadence.rs:
  the test of an open note sealed by the pass that brought it due
core/doc/architecture/application-api.md:
  the trap "Every pass seals the note an editor holds open" says which
  reading step 7 uses
```

No core message changes, so the Flutter bindings are not regenerated.
No mobile file changes.

## Task Checklist

1. Check the assumptions under "Definition of done" against the tree.
2. Write the test and the clock mode first; run it on the unchanged
   code and record in `40-log.md` that it fails, with its output.
3. Change `seal_open_records` and its caller.
4. Run the test again; then the three product checks.
5. Edit the trap in application-api.md.
6. Write `50-result.md`.

## Boundaries

- **Do not change `close()`** (engine.rs:850-856). It reads its own
  clock on purpose: it runs outside a pass, and nothing filters after
  it in the same call.
- **Do not change `bring_due_forward`** (engine.rs:1406-1419): its rule
  — a record owing nothing stays `NULL`, an earlier due date is kept —
  is what keeps a pass from queuing anything for an open note nobody
  edited (`a_pass_over_an_open_note_owing_nothing_queues_nothing`).
- **Do not change the other clock reads in the pass**: the horizon in
  `seal_owed` (seal.rs:49), `fold_queued_into_checkpoints` (seal.rs:102),
  `compact_idle_notes` (compact.rs:22), `pulled_recently`, the readers'
  `now_millis`. None feeds the step 7 / step 8 pair, and threading one
  reading through them all is a different change.
- **Do not change `seal_owed`'s signature or the exit flush's
  `seal_owed(None, ...)`** (pass.rs:413): the exit flush seals every
  owed record whatever its date.
- **Do not change `records_owing` or `owes_edits()`**: the status must
  go on counting an unsent edit with no time bound
  (application-api.md, the `owes_edits()` paragraph).
- **Do not touch the rest of `seal_open_records`'s doc comment or
  pass.rs's module doc beyond the reading**: T031 rewrites their
  history narration (S11, S12). Change only what this task makes false
  or adds.
- **The default `ManualClock` must keep answering every read the same**:
  19 test files rely on it.
- No ADR changes; ADR-0016 (the cadence) is implemented, not altered.

## Definition of done

Product checks, from `core/` (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree at `12fc8927`, to check before the first
edit:

- `seal_open_records` is called only from `pass.rs` `refetched`.
- `seal_open_records` reads the clock once, at its top, and nothing
  else in it depends on the time.
- `Device` and `Engine` in
  `core/crates/keepclone-sync/tests/support/mod.rs` are typed to that
  file's `ManualClock`, which is a tuple struct over `Rc<Cell<i64>>`;
  each test file builds its own `Account` around one.
- `Device::pass` runs a sync pass (`sync_pass`), not the exit flush.
- A note created and edited through the test `Device` with
  `engine.open(id)` and no clock advance is not due by the cadence, so
  only step 7 can bring it into the pass.
- The trap "Every pass seals the note an editor holds open" is in
  `core/doc/architecture/application-api.md` and binds pass.rs and
  engine.rs.

## Shared with tasks in flight

```yaml
T031 (ready, after T030; core and mobile):
  engine.rs — S12 rewrites the doc comment of seal_open_records, the
    function this task changes. Same lines: a textual merge.
  pass.rs — S11 rewrites the module doc at :64-65; this task changes
    :428-430. Different places.
  application-api.md — T031 edits :657, :1294, :1337-1340, :2827-2832
    and near :519; this task edits the trap at :1238-1277.
  Whichever lands second rebases; no shared decision.
T030 (executing; core and mobile): application layer, messages.rs and
  the bindings. No shared file.
T033 (being prepared; core): application.rs `start` and the `Start`
  section of application-api.md. Same page, different section.
```

## Risks

- **A test that cannot fail.** If the clock's step times the number of
  readings in a pass reaches the cadence, the note is due on its own
  and the test passes on the old code too. Shown by the test failing on
  the unchanged tree (checklist step 2).
- **A ticking clock trips another time rule in the pass** — the
  transfer budget, a request bound, `pulled_recently` — and the pass
  ends differently. Shown by the pass's outcome and by the test
  asserting what reached the server, not only that the pass returned.
- **A merge with T031 drops one side's words** in the doc comment of
  `seal_open_records`. Shown by reading the comment after the rebase:
  it must carry both T031's present-tense wording and this task's
  sentence on the reading.
