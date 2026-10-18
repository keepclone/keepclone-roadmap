# Log

- 2026-10-10 lead: the preparer reported a signal: "nobody here has checked what Keep shows for a very long title. Bounding the title reverses two written rules" (ADR-0031 r1, F054's criterion). RFC018, blocks B056. B056 stays at backlog, plan written for the answer.
- 2026-10-17 lead: the maintainer checked Keep on a phone and accepted RFC018 option d: Keep bounds the title's length at 999 characters with a toast, and draws it whole on the card. B056 re-scoped from bounding the card's title to that editor rule; description rewritten, plan removed, ADR-0031 r1 stands. Stays at backlog; needs preparing again.

## Execution (branch fix/B056-long-title-endlessly-tall-card, from 176a145b)

Under the lead: the lead set `in-progress`, commits the store and runs `roady task review`; this session commits the worked repository on the branch.

Assumptions under "Definition of done", checked against 176a145b:

- B045 landed — held. `git show 176a145b`: `api.rs` holds `#[frb(sync)] removed_by_return`; `CoreClient` has it as its third member; `FakeCoreClient` implements it with `returnRemoves`; bindings.md has "One call is synchronous, and only because it is pure".
- `title_insert` is the only typed/pasted path into a title — held. `grep insert_title` over `core/`: `editor/text.rs` (title_insert), `editor/content.rs` (write_title, for write_content), the two `Document` impls, and tests; `NoteOperation::TitleInsert` reaches `session.title_insert` only (`account/notes.rs:196`).
- No core test or example inserts a title past 999 — held. `grep repeat(` over `core/crates`: every long text is a body insert (`application_view.rs:172` is `InsertText`); `examples/state_size.rs:267` types "Camping trip" one character at a time.
- `NoteTitleField`'s `TextField` has no `inputFormatters` — held (`note_title_field.dart:76-95`); the controller is written only by `_clear` and the editor's two write-backs (`open_note_editor.dart:835`, `:1416`), none from the keyboard.
- `titleInsertIsRewritten` used only in `open_note_editor.dart` and its test — held, but at `:784` and `:1192`, not `:740` and `:1148`: B045 added 44 lines above them.
- `_say` reachable where `NoteTitleField` is built — held (`note_editor_screen.dart:576`, built at `:773`).

What the plan did not foresee:

- The core facade cannot re-export the document crate's `TitleInsertion` at its root: `api.rs` restates the struct under that name for the generator, and frb keys types on the bare name. `keepclone_core::title_insertion` returns `keepclone_document::editor::TitleInsertion` without a root re-export; the bare-name check after regeneration reports only the four known names.
- A fourth `CoreClient` member means every implementer changes: `_MineToo` in `open_note_editor.dart` (a one-line delegation beside the V7 removal; the Boundary on that file is about the keystroke path, which is untouched), and the test doubles in `withholding_core_test.dart`, `core_client_test.dart`, `open_notes_view_test.dart`, `phase_route_test.dart`, `note_pictures_test.dart`, `copy_notice_test.dart`, `withholding_core.dart`.
- The formatter was first written under `input/`; `mobile/doc/slices/editor/editor.md` says the files there hold no Flutter, so it moved beside the field as `lib/notes/editor/title_insert_formatter.dart`.
- bindings.md's section heading said "One call"; with two it is now "A call is synchronous only because it is pure", and the two pages that cite it follow.
- A widget test cannot tap a 999-character title: its centre is below the screen. The new test focuses it with `showKeyboard` instead.
- `cargo fmt` is not a toolbox row, only `--check`; its two complaints were fixed by hand.
- The first full `fvm flutter test` failed one test the plan did not list: `open_note_editor_test.dart` "a title insert holding a line break is reconciled". It wrote the controller directly, past any formatter, and asserted the reconcile V7 removes. Dropped; the widget test for claim 12 covers the line break through the screen.
- Tip: c47e20b6 on `fix/B056-long-title-endlessly-tall-card` (after review round 1); the slot is left detached there.
- Rebased onto 0324aafd (D040), at the lead's word: no conflict. D040's new section in bindings.md ("A doc comment in `messages.rs` is copied into the committed Dart") and its gate sentence sit apart from the renamed "A call is synchronous only because it is pure"; no page cites the old heading. Every gate was run again (B056-r2-*): the regeneration still changes nothing.
- 2026-10-18 lead, review round 1: exit back (2 findings: no test covers a replace inside a full title in one keystroke report, mutation `removed * 0` in title_insert_formatter.dart stays green; a package test comment still says one synchronous call). Gates and four mutations rerun by the reviewer; every check could run. Tip fc8258b7.

## Review round 1

- Finding 1 (blocks), no test for a replace inside a full title in one report: added "a word selected in a full title and pasted over with a longer one is asked about without the word, and cut to fit" to `note_editor_title_limit_test.dart`. It goes through the replaced-range branch of `_withInsert`. The reviewer's mutation (`removed * 0` in `_lengthLeft`) run here: that test fails, and the other 737 editor tests pass (B056-r3-mutation-length-left).
- Finding 2, `removed_by_return_test.dart:7` said "the one synchronous call": it now says one of two.
- Both folded into the one commit (`--amend`, message and footer kept). Tip c47e20b6. Format, analyze, mobile and package tests run again (B056-r3-*); no core or binding change, so no cargo run or regeneration.
- 2026-10-18 lead, review round 2: exit accept (0 findings; nit: an early line break in a comment at removed_by_return_test.dart:9). Tip c47e20b6.
