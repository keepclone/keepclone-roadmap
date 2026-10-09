# T087 — result

Branch `refactor/T087-read-each-change-once-on-import`, cut from
743eb61b (main, B136's merge), one commit, tip
**f5d6354c**. Under a lead: the lead
ran `roady task ready` and `start` and holds `roady task review` and
the store commit; the commit on the task branch is made here with the
lead's permission. The branch name is the lead's (`refactor/`); the
outcome is documentation only, so the commit's type is `doc`.

## Commit

```text
doc(core): say why an import into a held note still reads it twice

Before an import into a document that holds history, the crate reads
the blob's metadata, which Loro answers by parsing the whole blob; the
import then parses it again. The trap said so but gave no figure for
the paths that pay it. Measured in release, the read is 1-4% of a
compacted reopen, 1-2% of a keystroke, at most 3% of an arrived edit
and 6% of a pull. Skipping it would need a second import path for no
visible gain, so the read stands, with the figures beside it.

Closes T087
```

## Summary

Measured first, as V1 says. On every path the plan names, Loro's
metadata read is below 6% of what the person waits for, so V1 picks
**outcome 1**: no code change. The trap "Loro's blob metadata is a
decode of the blob" in `core/doc/architecture/document.md` now says,
per path, the read's cost, what it is a share of and why it stands,
and binds the three files that hold the paths. One case outside the
plan's measurement, the arrived edit into a note nobody typed in,
crosses 10% against the plan's narrow denominator and not against
what that refresh really waits for; it is a signal for the lead
(`40-log.md`, "Shares and the outcome V1 picks").

Where to look: the new paragraphs at the end of that trap.

## Acceptance Criteria

```yaml
AC1_measured_in_release:
  evidence: 40-log.md, "Figures" - the probe (recipe in the log, V4)
    twice at load 0.8-1.2, its two variants once each, and the toolbox
    row keystroke_over_a_session at load 0.7-1.4
  covers: compacted reopen at N = 0, 400, 800, 1,200, 1,600 (so 400 and
    1,600); a steady keystroke's delta import; an arrived edit into the
    open session; a pull merging one delta into a held note
AC2_per_path_shape_or_reason:
  evidence: document.md, the trap's paragraph "A document holding
    history still reads the metadata, and the read stands on every
    path", with the table of each path's read, denominator and share,
    and why each stands
  outcome: 1 on every path (no path at 10%; the pull V3 regardless)
  can_fail: on the base the trap has no figure for a non-blank path
    (its paragraph said only "each an updates blob parsed twice");
    `git diff 743eb61b -- core/doc/architecture/document.md` shows the
    paragraph replaced
AC3_outside_bytes_keep_the_cut_check:
  evidence: no Rust file changed (`git diff --stat 743eb61b` names
    document.md alone); `Document::import` and `horizon::reaches_cut`
    are as on the base
AC4_no_loro_patch_message_binding:
  evidence: same diff; Loro stays at 1.16.0 (Cargo.lock untouched)
AC5_core_gate_and_model_gate:
  evidence: Tests below
binding_reaches_the_callers:
  evidence: `cairn context core/crates/keepclone-sync/src/engine.rs`
    lists "Loro's blob metadata is a decode of the blob"; on the base
    it did not (the trap bound horizon.rs and map_record.rs only)
```

No load-bearing test was added, so no mutation was run: the outcome
changes no behaviour, and the evidence is the measurement and the
document.

## Changes

```yaml
core/doc/architecture/document.md:
  - trap "Loro's blob metadata is a decode of the blob": binds
    loro/document.rs, keepclone-sync engine.rs and keepclone-core
    account/notes.rs as well
  - its paragraph on a document holding history replaced by a claim,
    the four paths, a table of figures and why each read stands,
    placed after the blank-document table
```

The probe (`keepclone-document/tests/T087-probe.rs`) was written, run
and deleted; it is in no commit.

## Tests

```yaml
cargo fmt --check: clean (T087-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (T087-clippy.txt)
cargo test --no-fail-fast: 96 binaries, 1587 passed, 0 failed,
  55 ignored (T087-test.txt), the base's count; the tick guard passed
  in the full run
base, same command: 96 binaries, 1587 passed, 0 failed, 55 ignored
  (T087-base-test.txt)
model gate, three awk lines (doc/toolbox.md): each printed nothing,
  base and branch
cairn adr check: no findings (T087-adr-check.txt)
cairn arch check: no findings (T087-arch-check.txt)
keystroke_over_a_session in release, --ignored: 11 passed, run once
  on the base for the denominator (T087-keystroke-base.txt); no code
  changed, so step 7's second run does not apply
```

All outputs are in the lead's scratchpad, prefixed `T087-`.

## Documentation

- `document.md`, the trap above. Nothing else said the second parse
  was open: `grep` for "parsed twice", "read twice" and "T087" under
  `core/doc` and `doc` found nothing else.
- Left alone: `horizon.rs`'s doc comment (still true), the T084 table
  and the "Blank" paragraph.

## Steps the lead took over

`roady task ready`, `start` and `review`, and the store commit; the
branch was cut from main's hash, not `main` by name; the commit on the
branch was made here with the lead's permission.

## Follow-up

- **Signal: the arrived edit into a note nobody typed in.** 11-13% of
  export + `Session::import` (the plan's denominator), 3.0-6.5% once
  the row decode that refresh always makes first is counted. Taken as
  outcome 1 by V1's words ("what the person waits for"); if the
  denominator line was meant literally, outcome 3 follows (V6).
- **Unconfirmed: a compacted note that took another device's edits.**
  In the probe, the kept copy's import of a keystroke grew from 144 to
  959 µs over 1,600 keystrokes once another device's changes were
  imported into it, against 24-26 µs without them. The engine does
  not import a pull into the kept copy the way the probe did, so
  whether the app pays it is not known. A title if it is filed:
  "Find out whether typing into a trimmed note slows down after
  another device edited it".

Noticed: `Session::import` of an arrived edit costs 0.4 ms at the
start of a session and 2.3 ms after 1,600 keystrokes typed in it; it
is paid once per arrival.

Branch tip after the lead's doc commit and the rebase onto 7284e180: b1b0a395 (the task's own commit is f5d6354c).
