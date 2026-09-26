# Plan — T045

## Analysis

The premise was read at e185e52 and does not hold. What 64 counts:

```yaml
entry:     one TextChange the open note absorbed that the shell did not
           make (view_log.rs:42-52)
made by:   the session's Loro watch, one per text container per event
           (loro/document.rs:735-761)
event:     one per commit and one per import. An import computes one
           diff from the old version to the new and applies it as one
           InternalDocDiff (loro-internal 1.16.0 src/loro.rs:608-712),
           so each container appears once however many commits the
           bytes carry
pass:      imports into an open session once (account/notes.rs:488-519),
           after the whole pull has been stored; B117's skip imports
           nothing when nothing reached the note
per pass:  at most body + title + one repair commit = 3 entries
cadence:   a pass every five seconds in the foreground
           (application-api.md:875, :906)
```

Reaching the bound therefore takes 22+ passes that each moved this
note's text with no reconcile completing between them. The shell's
reconcile (open_note_editor.dart:699-760) starts once nothing is in
flight and is discarded only when a platform value lands during the
read — a gap of one `Note` and one `ResolveCaret` round trip, which
ordinary typing leaves after every keystroke. A pull of any size is one
entry per text. The existing refusal test
(application_view.rs:592) already reaches the bound with 65 separate
passes, which is the honest shape; nothing pins that one pass of many
changes stays one entry, and that is the fact the old reading got
wrong.

What the refusal costs, when reached, is everything typed from the
first refused keystroke to the read that follows: every later edit
names the same `_view` (open_note_editor.dart:567-571) and is refused
too, and `_showBody` writes the core's text over the field. Nothing is
written wrong; it is repainted away.

## Implementation Strategy

Pin the count at the two layers it is decided in, and write the bound's
reach and cost where the bound is read. No behaviour changes.

Rejected on the way:

```yaml
a longer log:       buys nothing reachable; the bound is a memory cap
                    and 22+ unread passes is not a case that arises
refuse, re-base:    the shell cannot re-base — it is handed a note, not a
                    diff (application-api.md); a re-base is the core's
                    and already happens inside the window
shell-side hold:    a three-way merge of the field's unsent text over the
                    repaint; real work, a new client-side merge, for a
                    loss nothing reaches. Worth reopening only if a
                    refusal is ever seen on a device
```

Default, open to veto: re-scope to the pin and the words (this plan).
Alternative in one line: cancel T045 with this analysis as the reason,
and leave the existing 65-pass test as the only pin.

## Files to Modify

```yaml
core/crates/keepclone-document/tests/text_changes.rs:
  a test that one import carrying many separate commits to the body and
  the title reports exactly one change per text — the fact the facade's
  count rests on, asserted where the file's header says commit
  boundaries are asserted rather than assumed
core/crates/keepclone-core/tests/application_view.rs:
  a test that one pass carrying more remote changes than the log keeps
  moves the note's view by exactly one, and that an edit named against
  the view drawn before it is applied at the rebased position rather
  than refused; the existing 65-pass test's doc comment says that it is
  65 passes, not 65 changes, that reach the bound
core/crates/keepclone-core/src/application/view_log.rs:
  KEPT's comment: what an entry is (one per import or commit per text),
  what reaching it takes (22+ passes that each moved the note with no
  read between them), and what the refusal costs a shell
core/doc/architecture/application-api.md:
  the "At most 64 unseen changes" paragraph under "An offset is counted
  in the view the operation names" says the same three things, and that
  a pull of any size is one change per text
```

## Task Checklist

1. Baseline: `cd core && cargo test -p keepclone-document --test
   text_changes` and `-p keepclone-core --test application_view` green.
2. Document test in `text_changes.rs`. Claim: an import whose bytes
   carry many commits (well over 64) to both texts reports exactly two
   changes, one per text, in the order the file's other tests use.
3. Facade test in `application_view.rs`. Claim: after one pass carrying
   more than 64 remote changes, `Note.view` is the drawn view plus one,
   and a keystroke named against the drawn view answers `Edited` and
   lands where the person pointed. The remote changes must reach this
   device in one pass — a helper that syncs between them tests the other
   thing.
4. Show each new test can fail: a temporary mutation that makes the
   thing it pins false turns it red; reverted, and the mutation named in
   `40-log.md`.
5. Reword the 65-pass test's doc comment to say it is passes that reach
   the bound.
6. `KEPT`'s comment in `view_log.rs`; comment lines only.
7. The bound's paragraph in `application-api.md`.
8. Done gate.

## Boundaries

```yaml
view_log.rs:        KEPT stays 64; absorb, holds, forget_before and the
                    transform are untouched — only comment lines move
editor.rs:          untouched, forget_reset_views included (its reset
                    finding is filed separately, not fixed here)
messages:           no Command, Reply, Failure or CoreEvent change;
                    ViewOutOfDate keeps its fields and its meaning
CRDT semantics:     keepclone-document/src is untouched; the watch and
                    the import are pinned, not changed
mobile/:            untouched — the reconcile, _view, _generation and
                    the refusal path stay as they are; no shell hold
docs:               mobile/doc/architecture/editor.md is not edited; the
                    bound is the core's to describe
tests:              the existing 65-pass refusal test keeps its body and
                    its assertions; only its doc comment changes
```

## Definition of done

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test                                         # all green
git diff --stat -- mobile/ frontend/ backend/                 # empty
git diff -U0 -- core/crates/keepclone-core/src core/crates/keepclone-document/src | grep '^[+-][^+-]' | grep -v '^[+-] *//'   # nothing
grep -n "per import" core/crates/keepclone-core/src/application/view_log.rs   # the new comment
```

No emulator or phone step: nothing a person sees changes, and
composition is not involved.

## Risks

```yaml
the Loro reading is wrong for some bytes:
  a snapshot-mode import (can_reset_with_snapshot) or a pending import
  completed later could emit its own event. The document test fails
  then, and the task stops and comes back — the premise would partly
  hold and the plan's shape is wrong
the facade test passes for the wrong reason:
  the other device's changes crossing in several passes, or the test
  reading the view through a helper that reconciles; the view-plus-one
  assertion is what shows it, and step 4 is what shows it can fail
B115 is ready and touches the same two files:
  view_log.rs and application_view.rs; the edits here are a comment and
  appended tests, so a rebase is mechanical whichever lands first
```
