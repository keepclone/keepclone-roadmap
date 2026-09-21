# Result

## Commit

```text
fix(editor): land an edit where it was typed, not where the text moved

An offset counted in the text a field is showing was applied to the
document as it stood, so a character typed while another device's
edit had reached the core and not yet the field landed shifted by
whatever that device had inserted before it. Nothing was lost and
text was misplaced, which is an anomaly Keep does not show, and a
shell cannot fix it: it is handed a note, not a diff.

So an operation names the view it was computed against, the session
writes down every change to the open note's text the shell did not
make, and the core reads the offset through them before applying it
and transforms each of them against the operation as it passes. The
core's own automatic edit -- the marker a return continues -- is the
same defect from a second source and goes through the same log.

A delete drawn around an insertion the shell had not seen keeps it:
several spans, right to left, in one commit, so it stays one change
and one undo step. A line or gap index cannot be rebased at all and
is refused by name, as is a view the log no longer reaches; both are
a reconcile on the shell's side, and there is no retry.

Closes B041
```

One commit on `fix/B041-edit-offsets-against-an-older-view`, rebased
onto `9db7ea9789424d020e6ba63cadfaf8f49cd6991a` (`F111`), and folded
back into one commit after the review.

## Summary

The vocabulary gained four things and no new enum: `view: u32` on
`Command::Edit`, on `Command::HoldCaret` and on the `Note` answer, and
`Failure::ViewOutOfDate { note_id, view, held }` beside them.

Underneath, the document reports what each commit and each import did to
the note's two texts, as lengths rather than strings; the editor keeps
those per open note as a log the shell has not drawn; and an operation's
offsets are read through the entries after the view it named, while each
entry is transformed against the operation as it passes — the two halves
of Jupiter's server side. An operation naming the view the core holds
takes no transform at all.

Where to look first: `core/crates/keepclone-core/src/application/
view_log.rs` is the whole transform, and `Application::edit` in
`application/editor.rs` is the order it runs in.

## Changes

```yaml
core/crates/keepclone-document/src/document.rs:
  TextField, TextEdit, TextChange, and two methods on the Document
  trait: watch_text_changes and take_text_changes.
core/crates/keepclone-document/src/loro/document.rs:
  a root subscription behind those, its sink, and the handle — renewed
  with the document compaction puts in its place.
core/crates/keepclone-document/src/session.rs:
  forwards both, and gains delete_spans / title_delete_spans.
core/crates/keepclone-document/src/editor/text.rs:
  delete_spans: several ranges right to left in one commit, each
  keeping delete_text's line-attribute rule; title_delete_spans too.
core/crates/keepclone-core/src/account/notes.rs:
  open_session watches; take_text_changes forwards; NoteOperation's
  DeleteText and TitleDelete carry spans rather than one range;
  refresh_open_notes records a fork-reset note.
core/crates/keepclone-core/src/account.rs:
  the set of reset open notes.
core/crates/keepclone-core/src/application/view_log.rs (new):
  the log, the cap, the offset and range transforms, the delta
  transform and which side of it wins a tie, what an operation writes,
  what normalises two spellings of one delta, and what it is refused
  for.
core/crates/keepclone-core/src/application/editor.rs:
  the log on Editors and its lifetime, the order of one Edit, the
  refusal, HoldCaret's rebase, the view on the Note answer.
core/crates/keepclone-core/src/application/messages.rs:
  the four vocabulary lines.
core/bindings/flutter/src/frb_generated.rs
mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated; `api.rs` needed no change, as the plan expected.
mobile/lib/core/core_editor.dart:
  edit and holdCaret take the view, and say what it indexes.
mobile/lib/notes/editor/open_note_editor.dart:
  _view beside _shown, taken from Note.view in the same statement that
  takes the text; every send names it; refresh() does not take it;
  ViewOutOfDate is a reconcile.
core/doc/architecture/application-api.md:
  "An offset is counted in the view the operation names" — what view
  counts, the cap, the refusal, and what a straddled delete does.
mobile/doc/architecture/editor.md:
  the window trap is replaced by "An operation names the view it was
  computed against"; V11's content divergence is named there, where the
  next reader looks, and not fixed.
mobile/doc/architecture.md, mobile/doc/slices/editor/editor.md:
  the two rows that point at that page say what it now carries.
```

## Tests

```yaml
core/crates/keepclone-document/tests/text_changes.rs (new, 8):
  what the watch reports — the unit, the per-root split, the apply
  order, that a mark-only change is not reported, that an operation's
  second commit is a change of its own, and that compaction's
  replacement document goes on reporting.
core/crates/keepclone-core/tests/application_view.rs (new, 37):
  every row of the plan's matrix, each through Session::dispatch; the
  tie the two halves of the transform have to answer alike, in its
  forward and its backward shape; what the log drops, and what a fork
  reset takes with it; and a seeded randomized test over five seeds
  whose oracle is a model of the whole document — random local
  operations named against one older view, interleaved with random
  imports, with deletions inside what an earlier import wrote, and with
  the other device putting text exactly where the person is about to
  type.
core/crates/keepclone-core/src/application/view_log.rs (5):
  the delta-against-delta transform, which no session test names
  directly.
mobile/test/notes/editor/open_note_editor_test.dart (4 new):
  every send carries the view; a read moves it; a refused view
  reconciles and cannot loop; a repaint does not move it.
```

Every load-bearing claim was shown to fail: the rebase skipped (the
description's own case goes red, character for character), V3's
tie-break flipped, the straddled delete collapsed to one range (the
remote text is seen lost), the automatic tail not logged, the log not
pruned, the renewed subscription dropped, the fixture's `view` drifted
(both the Rust replay and the Dart fake red), the shell's view adoption
dropped. Each is in `40-log.md` with its output.

The whole done gate ran green, `tool/measure` included, against the
shared stack. The keystroke over the bridge is 995us median after and
989us before, both from the release library. Re-run after the review:
`cargo test` 855 passed, `mobile fvm flutter test` 302 passed, the
analyzer and `cairn arch check` clean, and regenerating still moves
nothing. `F111` touched nothing under `core/`, so the release, NDK and
`tool/measure` lines were not re-run.

**By hand, not run**: `F113`'s check 4 on a device. It needs the
emulator, which this session was told not to restart. Note for whoever
does run it: that check's own caveat — "a shifted character is the known
trap" — no longer describes the system. Both texts now land where they
were typed, and a shifted character there is a defect, not the expected
reading. The archived task itself was not edited.

## Documentation

Updated in the same pass: `core/doc/architecture/application-api.md` and
`mobile/doc/architecture/editor.md` (see Changes). Deliberately left
alone: `core/doc/architecture/bindings.md` — nothing about the bindings
changed, `api.rs` included; `doc/toolbox.md` — no command was added or
respelled.

## Follow-up

```yaml
the Unicode-scalar delta unit is pinned on the host only:
  `view_log` is compiled out on wasm32, so no wasm build runs the
  transform today, and the unit is argued from the crate features
  (`loro` exposes no `wasm` feature, so loro-internal's is off in every
  build here) rather than asserted there. The wasm binding names neither
  keepclone-document nor loro and exposes the crypto and storage surface
  only, and there is no `cargo test --target wasm32` row, so asserting
  it there means giving that binding a document surface first. A task
  when the web shell reaches the editor, which is when it starts to
  matter.
V11, named and not fixed:
  a return on a line holding only a list marker deletes the marker and
  inserts no line, so the field holds text the core does not. It is a
  content divergence, not a moved offset, and no transform repairs it.
  The edit answers `automatic`, so the reconcile closes it. Written up
  on mobile/doc/architecture/editor.md; a task of its own if it ever
  shows on a device.
the plan's step 6, corrected:
  the kept entries are transformed against the operation counted in the
  view it named, not against the change the document reported, which is
  counted in a different text. The document is still the judge of
  whether the operation did what its offsets said, and an operation that
  did something else has all of what it wrote written down as unseen.
  `40-log.md` has the argument; `30-plan.md` was left as the maintainer
  agreed it.
a line-indexed operation refuses on any unseen change:
  including one that only moved the title, which cannot have moved a
  body line. The plan's step 3 says so, and the cost is one lost tap in
  a window that no keystroke can reach. Worth narrowing only if it is
  ever seen.
```
