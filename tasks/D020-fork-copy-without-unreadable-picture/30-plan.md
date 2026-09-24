# Plan — D020

## Analysis

What the fork does with a picture it cannot read, at `929c11a`:

```yaml
core/crates/keepclone-sync/src/fork.rs:
  keep_as_copy :79        copy = from_local(the device's document);
                          reseal_shared_pictures runs before the marks
  reseal_shared_pictures :144
    :157-159  no entry the reset note also names: the copy keeps every
              address as it is, nothing is sealed
    :160-162  otherwise every entry comes off and is written again in
              order
    :164-166  an entry the reset note names and `resealed` answers None
              for: `continue`, so it is never written back. The copy
              is still made (no error, no notice field)
  resealed :187           None when blobs::bytes_of has no bytes, or
                          open_blob fails (no key here opens them)
  doc table :128-131      "left off the copy ... nothing is lost by
                          dropping the entry rather than the copy"
core/crates/keepclone-sync/tests/attachments.rs:
  a_copy_is_still_made_when_a_shared_picture_has_no_bytes_here :769
    pins it for the no-bytes case: one notice, the copy names no
    picture, the note that stays names `shared`. Its comment :799
    says dropping the entry "costs nothing (§4)"
  no test drives the no-key case (bytes held, open_blob fails)
```

A delete forever of the note that stays (`delete_record`, or its
tombstone in `apply.rs`) queues the deletes of the addresses only it
names (`queue_deletes_of_note`); the unreadable picture is one of them,
so it goes, as `ADR-0014` §5 decides for any picture no note names.

What says otherwise, or reads as if it did:

```yaml
core/doc/architecture/sync.md:471-500   the trap: "the copy keeps its
    text, its version, its pictures and its history. There is nothing
    to count and nothing to warn about"
doc/architecture/sync-loop.md:183-187   "It owns its text, its history
    and its pictures — every one the note also shows is sealed again"
core/doc/architecture/attachments.md:395-397   the table row: "left off
    the copy, and the copy is still made: the picture is still on the
    note that stays" (true; silent on the note being its last holder)
doc/adr/0014-attachments-as-content-addressed-blobs.md:404-405
    Cost accepted: "goes without one this device holds no bytes for"
    (true; silent on the key case and on the later loss)
doc/adr/0027-...md 2026-09-23 revision   "every picture the copy shows
    that the original also shows is sealed again"; "the copy keeps ...
    its pictures". True of what the copy shows and holds: unchanged
```

The shell: the copy review's `_VersionCard` draws title and body, no
pictures, so the review shows no difference either way. In the notes
list the copy's card draws the pictures the copy names, one fewer than
the note's. `NoticeRow` carries copy id, note id and cause; no count.

## Implementation Strategy

Say it where each reader already looks, once in full (the trap) and
elsewhere as a clause that points at it. No code, no new test, no
shell change.

**Where the fact goes.** The trap "A note deleted for good takes nothing
from its copy" already binds `fork.rs` and the Delete-forever dialog,
which are exactly the two places someone could write code assuming the
copy carries every picture (a warning that counts nothing, a fork that
downloads). So the sentences go into that trap, not a new one. The
heading stays true (nothing is taken *from the copy*); the paragraph
names the exception to "its pictures" and the accepted loss. Wording
names "whatever takes the picture off the note that stays, a delete
forever among them", so `F147`'s answer to its open question 3 (Keep
mine may drop pictures only the note had) does not make it false.

**ADR.** `00-RULES.md`: a record changes when its reasoning does.
ADR-0014 §4's argument (seal from bytes held, never download inside the
flush, the copy is still made) is unchanged; ADR-0027's 2026-09-23
revision speaks of what the copy shows and holds, and stays true. What
the maintainer decided is a cost, and ADR-0014 already has a Cost
accepted line for exactly this copy. Options:

| | Where the acceptance is recorded | For | Against |
|---|---|---|---|
| A | Architecture docs only | No record touched; reasoning is unchanged | The accepted loss lives only in prose describing the build, and ADR-0014's cost line stays silent on it |
| **B** | A + one clause on ADR-0014's cost line, no Revisions entry | The cost sits beside the one it extends, where a reader weighing §4 looks | A record edited without a dated entry |
| C | B + a Revisions entry and `revised` date | Traceable in the record | A Revisions entry for an unchanged argument, which the section exists to explain |

**Default: B** (open to veto). The line becomes, in substance: a copy
goes without a picture this device holds no bytes or no key for, and
deleting the note that stays for good then deletes it; accepted as rare
(maintainer, 2026-09-23). ADR-0027 unchanged.

**Test.** The no-bytes case is pinned today (above), and a test that
the picture is gone after a delete forever would pin an accepted loss,
which nobody wants to fail on the day it is fixed. **Default: one test
for the no-key branch** (the lead's flip on 2026-09-24, open to veto):
bytes held, `open_blob` fails, the copy is still made without the
picture and the original keeps it. It guards `resealed` against a `?`
that turns a missing key into a failed pull, and is seen red by that
mutation; the gate gains `cargo test`. The alternative is no new test.

**Shell.** **Default: nothing** (open to veto). The review draws no
pictures, and saying "a picture was left off" needs the core to record
which, a notice field and a message change for a case accepted as rare.

**Comments under `core/crates/`.** The `fork.rs` table row and the test
comment say "nothing is lost" / "costs nothing" unconditionally; each
gains the condition (while the note that stays keeps it) in a few words.
Keep docs true; no behaviour moves.

## Files to Modify

```yaml
core/doc/architecture/sync.md:          the trap's paragraph: the
                                        exception, the accepted loss,
                                        "nothing to count" narrowed
doc/architecture/sync-loop.md:          "every one the note also shows"
                                        qualified, links the trap
core/doc/architecture/attachments.md:   the table row, or a sentence
                                        under it, says the note that
                                        stays is its only holder; links
                                        the trap
doc/adr/0014-attachments-as-content-addressed-blobs.md:
                                        Cost accepted, the copy line
core/crates/keepclone-sync/src/fork.rs: doc table's third row only
core/crates/keepclone-sync/tests/attachments.rs:
                                        the comment at :799 only
```

## Task Checklist

1. Baseline: `cairn adr check`, `cairn context` on `fork.rs`, and the
   greps below, before any edit.
2. The trap in `core/doc/architecture/sync.md`: one or two sentences,
   heading and `binds:` untouched.
3. `sync-loop.md` and `attachments.md`: a clause each, pointing at the
   trap.
4. ADR-0014's cost line (default B).
5. The `fork.rs` table row and the test comment.
6. Read every edited sentence against `F147`'s open question 3: none
   says the picture stays until a delete forever and only then goes.
7. Gate.

## Boundaries

- **No code under `core/crates/`**: `reseal_shared_pictures`,
  `resealed`, `keep_as_copy` and every test body stay as they are.
  Only the two comments named above.
- **No new trap and no heading change.** The existing trap binds the
  right files; a second one would split the fact from its rule.
- **ADR-0027 unchanged**, and no Revisions entry in ADR-0014 (default
  B). ADR-0014 §4's table and prose stay: they are true.
- **`mobile/` unchanged**: no copy-review wording, no notice field. The
  Delete-forever dialog's comment (`confirm_delete_forever.dart`) says
  a delete takes nothing from copies, which stays true of what they
  hold; leave it.
- **`frontend/`** is the read-only reference.
- **`F147`'s files and its open question 3** are its own: D020 does not
  decide what Keep mine does with the note's pictures.
- Dated design notes are not edited.

## Definition of done

```sh
cairn adr check                                         # no findings
cairn context core/crates/keepclone-sync/src/fork.rs    # lists "A note deleted for good takes nothing from its copy"
grep -n "no key" core/doc/architecture/sync.md          # a line inside that trap
grep -n "nothing is lost by dropping" core/crates/keepclone-sync/src/fork.rs   # returns nothing
grep -n "costs nothing" core/crates/keepclone-sync/tests/attachments.rs        # returns nothing
git diff --stat -- core/crates                          # fork.rs and tests/attachments.rs, comment lines only
git diff -- doc/adr | grep -c "^+.*Revisions\|^+revised"   # 0
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean (doc-comment lints read the table)
```

`cargo test` is in the gate (the no-key test).

## Risks

- **The sentence overclaims the other way**, e.g. "the picture is lost
  when the note is deleted", when any removal from the note that stays
  loses it, `F147`'s Keep mine possibly among them. Shows as a sentence
  naming delete forever as the only way; checklist step 6.
- **The trap stops reading as a rule.** Two sentences of exception can
  bury "nothing is taken from the copy"; the exception comes after the
  rule and says it is about a picture the copy never held.
- **A doc-comment edit trips clippy** (`doc_lazy_continuation` on the
  table): the gate's clippy line shows it.
