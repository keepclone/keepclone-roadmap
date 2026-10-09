# Plan

## Open to veto

Closed by the preparer under a lead, each with the best-grounded
default. None touches ADR-0032: the words are the list's own, not
sync's.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| V1 | Does a view whose update failed keep answering its old cards, or refuse? | **Refuse** `ViewCount` and `ViewWindow` while a walk of every note still fails. The shell shows its existing panel: "Your notes could not be read. Try again." | `OpenView` over the same fault already refuses, so the person meets one answer for one fault whether the list was open or not. The shell already draws a refusal and recovers from it, so no new words and no new screen state. Old cards that stay tappable can name a note that is gone. | Keep the cards and raise a notice: a new event, a second event to clear it, a banner and its words in the shell, and a list frozen for good under a banner while the fault stays. |
| V2 | Which vocabulary carries the report? | The view's own: one `ViewChanged` over the cards it held, then the refusal of the read, with the `Failure` the existing `refusal(AccountError)` gives (`Internal` for a store fault). No new event, reply or failure variant. | `F109`'s `NoticeRaised` carries a copy of a note and `Status` is ADR-0032's sync status; neither fits a local read fault. `ViewChanged` says a range "is not what the view last answered", which is true when the next answer is a refusal. | A `ViewFailed { view_id }` event or a `ViewBehind` failure: a message shape change for what the existing pair already says. |
| V3 | Does a read of a failed view retry? | **Yes.** `ViewCount` and `ViewWindow` on a view whose `current` is `None` walk every note first; success answers normally and makes the view current again, failure refuses. | Without it Try again re-reads the same refusal until some other write happens to reproject. A fault that cleared by the time the shell reads shows no panel at all. | Refuse until the next reprojection: Try again does nothing. |
| V4 | When is the `ViewChanged` raised? | On the transition only. The update that fails a current view raises one, over `0..` the cards it held (an empty view raises `0..0`, still one event). The first update that succeeds after a failure raises one over `0..` the larger of the cards held before and after, whether or not a card moved. A view already failed that fails again raises nothing. | The shell has already read (and either drawn the panel or been answered) after the first event. Without the recovery event a panel stays over a view that is whole again when the walk drew the same cards. | One event per failed update: a failing walk per command while the fault stays, for no new information. |
| V5 | Do the doc comments on `ViewChanged`, `ViewCount` and `ViewWindow` change? | **Yes**, to say a read can refuse after a failed update and that a `ViewChanged` may name the whole view after one. The Flutter binding is regenerated: a doc-only diff in the generated Dart. | Root `CLAUDE.md`: document what a public API returns and throws. The generated Dart carries the doc comments (backlog `D040`). | Leave `messages.rs` alone to skip the regeneration: the shell's reader would not learn that a read can now refuse. |
| V6 | Does the shell change? | **No source change.** One test in `mobile/test/notes/list/open_notes_view_test.dart` pins the person's half: a range whose read is refused shows the trouble, and a later range or a retry whose read answers clears it and draws the cards. | The behaviour exists in `OpenNotesView` and is untested on the recovery side. Its fake `_Account` already refuses a count on demand; fakes go in the test file (`mobile/CLAUDE.md`). | A new test file: a second fake of the same view beside the first. |

## Analysis

```yaml
core, at b2d52235:
  application.rs:
    reproject:   read_changes once, then follow per view, then
                 forget_changes. Its doc comment ends with the false
                 sentence "The next command to read the account fails in
                 the caller's hands".
    follow:      on Err from the shared reading or from redraw:
                 `view.current = None; return None;` — no event.
                 On Ok: ViewChanged only when moved_since(before) is Some.
    redraw:      a walk of every note (project) and View::redraw; reading
                 None → newest_change() for `through`.
    view_count / view_window: `&self`, answer the kept cards; only
                 NoSuchView refuses. Dispatched from dispatch_now, which
                 is `&mut self` and returns no events for a read.
    open_view:   refuses with refusal(error) when the walk fails.
    refusal():   AccountError → Failure; a store fault is Internal.
    forget_changes: skips views with current None, which is right: such
                 a view walks anyway.
  application/views.rs: View::current is `None` exactly when the last
    update failed (View::new and View::redraw always set it).
  what can fail a view's reads: the engine's local store only
    (note_changes_since, held_notes / notes, attachment_standing,
    labels_snapshot, newest_change); no network, no sign-in state.
  tests/application_view_follows.rs:
    a_view_whose_update_failed_is_whole_after_the_next_that_succeeds
    breaks one note's stored row (`store(.., &[0x00, 0xff])`), asserts no
    ViewChanged and that the kept cards read back, then repairs the row
    and checks the next write through Watched::send. Watched::check
    asserts each raised range equals a positional scan of before/after.
  doc: application-api.md, "The projection, and how a range is
    computed": the pseudo-code and the paragraph "A view whose projection
    will not build keeps the cards it last answered and raises nothing",
    which also names T030 by id.

shell, at b2d52235 (no change planned):
  open_notes_view.dart:
    _followed:   ViewChanged for this view → pending range → _drain.
    _redraw:     ViewCount, then ViewWindow over the range; a refusal
                 that is not NoSuchView → _stopWith(refused, failure);
                 success clears trouble.
    retry:       view open → pending 0..∞ → _drain.
  notes_list_screen.dart _body / _sentenceFor: trouble → TroublePanel,
    "Your notes could not be read. Try again." ("The trash could not be
    read." in the trash; SignedOut its own sentence).
  today, on a failed update: no event, nothing is read, old cards drawn.
```

## Implementation Strategy

Core, in `application.rs`:

1. `follow` remembers whether the view was current before the update.
   On a failure of a current view it drops `current` and raises one
   `ViewChanged` over the cards it held, with the update's `origin`. On
   a failure of a view already failed it raises nothing.
2. On success after a failure, `follow` raises a `ViewChanged` over the
   whole view (V4) instead of the positional diff. Every other success
   is unchanged.
3. `view_count` and `view_window` take `&mut self`. For a view whose
   `current` is `None` they redraw first (the existing `redraw` with no
   reading); a failure answers `Refused { failure: refusal(error) }`, a
   success answers as today. They still return no events.
4. The doc comment on `reproject` says what now happens, without the
   false sentence. `views.rs`'s doc on `current` stays true; touch it
   only if it stops being so.

Vocabulary docs, in `application/messages.rs`: the doc comments on
`ViewChanged`, `ViewCount` and `ViewWindow` (V5). No variant, field or
order changes. Then regenerate the Flutter binding.

Doc, `core/doc/architecture/application-api.md`: the pseudo-code and the
paragraph in "The projection, and how a range is computed" describe the
event and the refusing, retrying reads; the task id goes from the page.

Shell: one test (V6).

Rejected shapes: V1–V5's "Rejected" column. Also rejected: keeping the
failure's `AccountError` on the view to answer later reads — the retry
in step 3 produces a fresh error, so nothing is stored.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application.rs:
  follow (the two transitions), view_count and view_window (retry,
  refuse), dispatch_now only if the `&mut` change needs it, reproject's
  doc comment
core/crates/keepclone-core/src/application/messages.rs:
  doc comments on ViewChanged, ViewCount, ViewWindow — nothing else
core/crates/keepclone-core/tests/application_view_follows.rs:
  the V7 test rewritten to the new behaviour; new tests beside it
core/doc/architecture/application-api.md:
  "The projection, and how a range is computed"
generated, by the regeneration row, not by hand:
  mobile/packages/keepclone_core/lib/src/rust/** (doc comments)
  core/bindings/flutter/src/frb_generated.rs (if it moves at all)
mobile/test/notes/list/open_notes_view_test.dart:
  one test, appended, using the file's own `_Account`
```

## Task Checklist

1. Check the assumptions under Definition of done against the tree.
2. Core: steps 1–3 of the strategy.
3. Core tests, each a claim to prove (mechanism is the executor's):
   - an update that fails an open view raises exactly one `ViewChanged`
     for it, naming every card it held, and its reads refuse while the
     fault stays;
   - a second failing update raises nothing more for that view;
   - once the fault is repaired, a read answers the whole current view
     with no other command in between;
   - once the fault is repaired, the next write raises a `ViewChanged`
     over the whole view even when no card moved, and the view equals a
     fresh one;
   - an empty view that fails still raises its event;
   - every existing `application_view_follows.rs` test still passes
     unchanged, which is what holds "a view that has not failed raises
     exactly what it raises today".
4. Doc comments in `messages.rs` and on `reproject`; the doc page.
5. Regenerate the Flutter binding and run its gate (the toolbox row).
6. The shell test (V6).
7. The product checks.

## Boundaries

- **No new or changed `Command`, `Reply`, `Failure` or `CoreEvent`
  variant or field.** Only the three doc comments in `messages.rs`. A
  shape change would need the shell to change with it, and V2 says the
  existing pair carries the report.
- **No change to `Status`, `status.rs`, `sync.rs` or any sync words.**
  ADR-0032 governs what the app says about sync and is the maintainer's;
  a stale list is not a sync state. A plan step that seems to need it
  stops and is reported.
- **Do not change how a current view follows a write**:
  `replace_written`, `read_changes`, `forget_changes`, `Reading::serves`,
  `Drawing::place`, `moved_range`. `T092` measured them
  ("What a reprojection costs"); a view that has not failed must raise
  the same ranges and cost the same.
- **`Watched::check`'s exact-range assertion stays as it is** for every
  step that is not a failure or a recovery. The rewritten V7 test steps
  around it for those two steps rather than loosening it.
- **No mobile source change.** `open_notes_view.dart`,
  `notes_list_screen.dart`, `trash_view.dart` and
  `shared/trouble_panel.dart` stay as they are; the panel's sentences
  are not reworded. If the shell test shows the shell does not recover,
  that is a finding to report, not a fix to fold in here.
- **Generated binding files are written by the generator only**, never
  by hand.
- **No other doc task folded in at the regeneration** (`D036`, `D040`
  are their own).

## Definition of done

Product checks (from `doc/toolbox.md` and the component `CLAUDE.md`s):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   and the toolbox row's second-run hash comparison
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Message change: **no message shape changes**; three doc comments in
`messages.rs` change, so the Flutter bindings are regenerated and the
regenerated files are committed with the change.

Assumptions about the tree, to check before the first edit:

- `View::current` is `None` only after a failed update; `View::new` and
  `View::redraw` always set it.
- Every failure `follow` can meet is a local store fault; no view read
  answers `SignedOut`, `Offline` or `AccountFull` in an ordinary state.
- `view_count` and `view_window` are reached only from `dispatch_now`
  (and the session's dispatch over it), which already holds `&mut self`.
- The V7 test is the only test that breaks a view's update on purpose.
- No shell other than `OpenNotesView` reads a view: the trash screen
  goes through it too, the web shell does not exist yet.
- `open_notes_view_test.dart`'s `_Account` can refuse a count and then
  stop refusing, and can raise a `ViewChanged` (`refusingCountWith` and
  the range tests).

## Shared with tasks in flight

```yaml
T117 (executing, mobile test fakes):
  mobile/test/notes/list/open_notes_view_test.dart — T117 replaces the
  file's decorator with the shared holding fake. T030 appends one test
  and changes nothing T117 touches; run it on a tree with T117 in, or
  expect a small merge in that file.
B062 (ready): reads messages.rs, changes it not; no overlap.
B058, B061, B064, U011: auth and sync screens and decisions; no shared
  file.
RFC013 (proposed): no shared code. Its option a would change Status and
  regenerate the bindings; if its follow-up runs at the same time, the
  generated files conflict and one regenerates after the other.
T095 (backlog, not in flight): also works in reproject; whichever lands
  second re-reads follow.
```

## Risks

- **A panel over a list that is fine.** If the recovery event is missed
  on some path (a pass step, a transfer, a record pass), the panel stays
  until Try again. Shown by the core test that a repaired view raises
  over the whole view after the next write, across a command and a pass.
- **A transient fault now blanks the list** where it used to leave old
  cards. The read retries the walk first, so only a fault still there
  when the shell reads shows the panel. Shown by the read-after-repair
  test.
- **A read now does a walk**, up to ~50 ms at 10,000 notes, but only on
  a failed view; a current view's reads stay a slice of held cards.
  Shown by the unchanged measurement rows, if the executor runs them.
- **The generated Dart moves more than doc comments** if the generator
  or its inputs drifted. Shown by the regeneration diff; anything but
  doc lines is stopped and reported.
