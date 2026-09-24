# Log — B112

Branch `fix/B112-undone-attach-keeps-its-bytes`, cut from `main` at
d04fe2b (the commit the plan was prepared against).

## Baseline, before any edit

```text
cd core && cargo fmt --check                        clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test   passed 1135, failed 0, ignored 42 (78 binaries)
grep "self.run(|document| editor::add_attachment" session.rs
  480:  self.run(|document| editor::add_attachment(document, reference))
grep commit_outside_undo session.rs    449, 471, 509, 618 (none in
                                       add_attachment)
grep "The attach takes an undo step" application-api.md   no hit
grep -rn "attach step the removal spent" core/doc
  core/doc/architecture/document.md:1265
```

The third grep already answers nothing on d04fe2b: the sentence at
application-api.md:579-585 does not spell "The attach takes an undo
step" verbatim. The line cannot fail as written, so the doc edit there
is judged by reading it, not by the grep (see below).

## Red on d04fe2b, before the fix

The new tests and the FLIP, run against the unfixed session
(`self.run(editor::add_attachment)`, an ordinary commit):

```text
application_editor (T1-T3, T9, FLIP):
undo_after_an_attach_takes_the_typing_and_leaves_the_picture  FAILED
  left: [("milk", 0), ("milk", 1)]   right: [("", 1), ("milk", 1)]
a_picture_attached_and_undone_is_still_uploaded               FAILED
  server.blob(hash): left: None
every_picture_a_note_names_after_undo_and_redo_is_on_the_account FAILED
  95dab199…511c names no bytes
an_uploaded_picture_outlives_an_undo                          FAILED
  the undo took the picture off  left: 0  right: 1
the_first_undo_after_a_picture_delete_takes_the_typing        FAILED
  left: [("milk", 0), ("", 0)]   right: [("", 0), ("", 0)]
session:
a_picture_attach_leaves_nothing_to_undo                       FAILED
typing_before_a_picture_attach_is_still_the_next_undo         FAILED
  left: (["tea"], 0)  right: ([""], 1)
a_pending_write_before_a_picture_attach_stays_an_undo_step    FAILED
a_picture_attach_leaves_the_redo_it_found                     FAILED
attaching_the_picture_the_note_holds_writes_nothing           ok (T7:
  pinned by its mutation, below)
```

T2 first compared `server.blob(hash)` to the plaintext; the fake
server holds the sealed bytes, so it failed after the fix too. It now
asserts the server holds the address (as B101's upload test does) and
`AttachmentBytes` answers the plaintext. Its red above is `None`, which
the corrected assertion fails on the same way (and does under M1).

## Mutations, after the fix

```text
M1 commit_outside_undo -> commit in Session::add_attachment
   application_editor: FAILED 58 passed; 5 failed (T1, T2, T3, T9, FLIP)
   session: FAILED 45 passed; 4 failed (T4, T5, T6, T8)
M2 drop self.caret_moved()
   T5 stays green (see below); the toggle test:
   a_toggle_pressed_before_a_picture_attach_is_forgotten ... FAILED
M3 drop document.commit() before the add
   a_pending_write_before_a_picture_attach_stays_an_undo_step ... FAILED
M4 drop the contains check in editor::add_attachment
   attaching_the_picture_the_note_holds_writes_nothing ... FAILED
```

Each mutation reverted before the next.

## Plan corrected: T5 cannot pin `caret_moved()`

The plan gave T5 the mutation "drop caret_moved()". Under it T5 stays
green, in the plan's shape and in a stronger one (type, attach, type
again: two undos, then none). The reason is the measurement already in
`document.md`'s trap: a commit outside undo inside an open group folds
into no step, and the typing before and after it undo as two steps
anyway. So ending the typing step is not observable through undo here;
what `caret_moved()` does observably is forget the pending toggle. Added
`a_toggle_pressed_before_a_picture_attach_is_forgotten` (the removal's
own toggle test, for the attach), which M2 turns red. T5 stays, in the
stronger shape, pinning that the attach is no step between two runs of
typing; its doc comment claims nothing about the mechanism.

## Doc comments the change made false

- `Session::remove_attachment`'s doc comment described the attach step
  the removal spends. With no attach step that sentence is false; it is
  deleted. The method's code is untouched (Boundaries).
- `a_picture_deleted_on_another_device_comes_back_with_no_undo_or_redo`
  (a B101 test) said the pulled delete "spends the attach made here".
  Its doc comment now says the attach took no step; its body and
  assertions are unchanged, and it stays green.

`holding_a_picture` needed no fix: `export_checkpoint` commits what is
pending, so the helper reads the picture without the editor's commit
(the session tests are green after S1).

## Done gate, after the change

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings    clean
  (Checking keepclone-document … keepclone-wasm; Finished)
cd core && cargo test   passed 1145, failed 0, ignored 42 (78 binaries)
  = baseline 1135 + 10 new (4 application, 6 session; FLIP rewritten)
grep "self.run(|document| editor::add_attachment" session.rs  nothing
grep commit_outside_undo session.rs  449, 471, 501, 527, 636
  (501 is inside add_attachment, lines 490-502)
grep "The attach takes an undo step" application-api.md  nothing
grep -rn "attach step the removal spent" core/doc         nothing
git diff --stat -- core/bindings mobile/lib mobile/packages \
  core/crates/keepclone-sync                              empty
```

Friction: filed as `task-execute-B112.md` in the friction store (two
checks the plan wrote could not fail; the commit instruction against
`CLAUDE.md`'s `commit: never`).

## Round 2 (review)

Rebased onto 468176d (B102 landed): no conflict, and the branch touches
no generated file. Review finding L1: the session tests' module comment
still counted three writes outside undo; it now names four, the
picture's attach among them. Amended into the one commit.

```text
cd core && cargo fmt --check                          exit 0, clean
cd core && cargo clippy --all-targets -- -D warnings    exit 0, clean
  (Checking keepclone-document … keepclone-wasm; Finished)
cd core && cargo test   passed 1151, failed 0, ignored 42 (78 binaries)
git diff --stat 468176d -- core/bindings mobile/lib mobile/packages \
  core/crates/keepclone-sync                              empty
```

The first `cargo test` of this round failed two `keepclone-crypto`
argon2id tests: `…/agent-a28e8cc19c31cf26a/core/crates/keepclone-crypto/
vectors/argon2id.json: No such file or directory`. That was a test
binary another worktree had built into the shared target, with that
worktree's manifest path baked in, not this change. With every test
source touched, the rerun above is green. The count is 1151 against
round 1's 1145 because B102's tests came in with the rebase.
