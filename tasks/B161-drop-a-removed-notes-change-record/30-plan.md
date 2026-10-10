# Plan

## Open to veto

Defaults taken under a lead. Each is the obvious one; a veto changes
the strategy below.

```yaml
1:
  chosen:   drop the carets too, not only the view log
  rejected: the log only, as the title says
  why: >-
    close_note drops both for one reason ("a closed editor leaks no
    anchor"); carets over a gone document are the same leak
2:
  chosen:   one sweep in the facade after each step, forgetting the log
            and carets of every note no session holds
  rejected: the account reports a third set (take_ended_open_notes),
            filled at both removal sites
  why: >-
    two removal sites today, and a third that forgets the set repeats
    this bug; the sweep holds the rule wherever the session ended, for
    one lookup per open note per step
3:
  chosen:   the floor is raised at the drop, through Editors::retire
  rejected: leave it to OpenNote's renew, which already retires a
            leftover log
  why: >-
    the same rule as a close and a Start; no view number waits on a
    later open to become safe
4:
  chosen:   ResolveCaret with a removed note's token answers NoSuchAnchor
  rejected: keep NoteNotOpen by checking the session first
  why: >-
    a closed note's token answers NoSuchAnchor today; the shell treats
    every refusal of a resolve alike (open_note_editor.dart,
    _resolvedCaret, _answeredNow)
5:
  chosen:   the shell keeps its one CloseNote for a gone note; only the
            two sentences saying that close drops the log are restated
  rejected: stop sending it
  why: >-
    a shell behaviour change outside this task; one close per open is
    the shell's rule (T082) and costs one command
6:
  chosen:   one required test path, the purge
  rejected: a second for a fork reset whose row will not read
  why: >-
    both paths end in the same sweep; a row that will not read after a
    reset is not something the test harnesses here build cheaply
7:
  chosen:   ADR-0043's list of when kept changes are dropped stays
  rejected: add "or sync removes the note"
  why: >-
    the list names cases where an edit cannot be moved; an edit to a
    removed note is refused NoteNotOpen before any log is read
```

No message, binding or wire change: no build slot needed.

## Analysis

At 1de4f4ee.

**Where a session ends without the facade.** The account drops a
session in two places in the refresh that ends every pass step:

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  623-647  refresh_open_note: 631-634, the row no longer reads ->
           open_notes.remove(id), changed_open_notes.insert(id)
  612-621  reopen_reset_note: 613-617, a fork-reset row that will not
           read -> the same, and no reset_open_notes entry
  406-409  close_note: the third place, reached only through the
           facade's close_note
```

**What the facade keeps per note** (`application/editor.rs`):

```yaml
Editors (54-95):
  held, answered, newest_held:  the carets
  logs:                         the view log; the doc at 69-73 says it
                                goes with the session
  floor:                        raised by retire (100-104)
close_note (192-201):           carets dropped, retire, account close
close_every_editor (235-241):   the same for all, through retire_all
forget_reset_views (612-616):   renew for each reset note that reopened
```

**When the facade is told a step ran.** `Application::changed_notes`
(`application.rs:345-352`) runs `forget_reset_views` and drains
`take_changed_open_notes`. Every step that can refresh calls it:
`record.rs:270` (`record_events`, every step, refused or not),
`sync.rs:476` (`pulled`, the flush), `transfer.rs:248`,
`calls.rs:526`.

**Every log and caret exists only for a held note**, except after this
refresh. `renew` runs in `open_note` only when the account opened the
note; `log` is reached through `absorb_unseen` (592-596) only after
`take_text_changes` succeeded, which needs a session; `hold` is reached
only after `note_anchor` succeeded, which needs one too. So "no session
holds it" is exact for "the refresh dropped it".

**What happens today after the step** (the person sees nothing):

```yaml
NoteChanged { Remote }:  raised for the note
read, edit, HoldCaret,
MarksOn, Undo, Redo:     refused NoteNotOpen at absorb_unseen, before
                         any log is read or made
ResolveCaret:            the token is spent; note_resolve answers
                         NoteNotOpen (529-530)
OpenNote:                NoSuchNote for a purge; for a reset row that
                         reads later, renew retires the old log first
CloseNote:               retire drops the log; the account's close is a
                         no-op on the map
next pass:               refreshes held sessions only; leftovers untouched
Start:                   retire_all drops every leftover
```

The shell's editor sends that `CloseNote` once it is gone
(`mobile/lib/notes/editor/open_note_editor.dart`, `_gone` at 222-227;
`mobile/doc/architecture/editor.md` 882-895). Both say the close is
where the core drops the view log and anchors; after this task the step
already has.

**Existing tests that pin the replies**:
`core/crates/keepclone-core/tests/application_rows.rs`,
`an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused`
(340-386) and its helper `an_open_note_purged_elsewhere` (284-301).
That helper opens the note through the account before the facade
exists, so the facade has issued no view for it; the new test needs a
note the facade has read and held a caret in.

## Implementation Strategy

1. **Name the facade half of a close.** `Editors::forget(note_id)`:
   drop the note's carets from `held`, `answered` and `newest_held`,
   and `retire` its log. `close_note` calls it, then the account's
   close, as now.
2. **Sweep after each step.** An `Application` method in `editor.rs`
   (beside `forget_reset_views`) that collects every note id the
   `Editors` hold state for — logs, `answered`, `newest_held`, and the
   note ids in `held` — and calls `forget` on each one
   `self.account.holds_note_open` answers false for.
3. **Run it in the step.** `changed_notes` calls it after
   `forget_reset_views`. A reset note that reopened is held and keeps
   its renewed log; one that did not is swept.
4. **Docs.** The `Editors.logs` doc and the module head in
   `editor.rs` say the step that ends a session drops its log and
   carets too; `changed_notes`' doc says it. The two core pages and
   the two shell places named under Files to Modify.

Rejected on the way, beyond the veto table: filtering
`take_changed_open_notes` for notes no longer held (couples the
cleanup to the event set's meaning, which the attachments path also
fills); running the sweep after every command (no command but
`CloseNote` and `Start` ends a session, and both already clean up).

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Editors::forget; close_note through it; the sweep; the Editors.logs
  doc and the module head
core/crates/keepclone-core/src/application.rs:
  changed_notes calls the sweep; its doc comment
core/crates/keepclone-core/tests/ (application_rows.rs or
  application_view.rs, the executor's pick):
  the tests for the claims below
core/doc/architecture/application-api.md:
  "A pass that changed no open note raises no NoteChanged" (2853-2863):
  the step that drops the session drops its view log and carets, and
  retires its views, as a close does
core/doc/architecture/sync.md:
  250-256, "a tombstone drops it": with its view log and carets
mobile/doc/architecture/editor.md:
  892-894: the CloseNote a gone screen sends is its one close; the core
  dropped the session, its view log and anchors in the step that
  removed the note
mobile/lib/notes/editor/open_note_editor.dart:
  the doc comment on _gone (222-227), the same claim; no code change
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the test for the first claim and see it fail at the base.
   Claim: after a pass whose step purges a note the facade has read
   and held a caret in, the facade holds no caret for it and its floor
   is past every view that note's log issued. Both are observable
   through public calls (`carets_held`, the view a read of another
   note opened afterwards answers).
3. Write the test for the second claim. Claim: across that same pass,
   a second note held open keeps its carets and its view: an edit
   naming the view it last read is not `ViewOutOfDate`, and its held
   caret still resolves.
4. Implement strategy 1-3.
5. Keep the replies pinned: the purge test in `application_rows.rs`
   (340-386) passes unchanged — read and edit `NoteNotOpen`, `OpenNote`
   `NoSuchNote`, `CloseNote` `Done`.
6. Docs (strategy 4).
7. Run the product checks.

## Boundaries

- **`account/notes.rs` is not touched.** The refresh, `close_note`,
  `take_changed_open_notes` and `take_reset_open_notes` keep their
  behaviour and their sets; the fix lives in the facade.
- **No change to `messages.rs`, the bindings, the wire or any reply
  variant.** The only reply that changes is `ResolveCaret` on a removed
  note's token (veto row 4).
- **`ViewLog` (`view_log.rs`) and how a view is judged** — `holds`,
  `is_current`, the rebase, `renew`, `log` — stay as they are.
- **The floor is only raised, through `retire`.** Never reset or
  lowered.
- **`close_note`'s order stays**: facade state first, then the
  account's close, so a refused close has still dropped the state.
- **No Dart code change**: in `mobile/` only the `_gone` doc comment
  and `editor.md`. The shell keeps its one `CloseNote` (veto row 5).
- **No ADR is edited** (veto row 7).

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
```

No device step: nothing the person sees changes.

Assumptions about the tree, to check before the first edit:

- `open_notes.remove` appears in `account/notes.rs` at three places
  only: `close_note`, `reopen_reset_note`, `refresh_open_note`.
- `Application::changed_notes` is the only caller of
  `forget_reset_views` and of `take_changed_open_notes`, and every
  caller of `Account::refresh_open_notes` (through
  `bring_open_notes_up`: `Account::record_stepped` at
  `account.rs:389` and `bootstrap` at `account.rs:294`) is followed in
  the same step by it, or holds no editor (`bootstrap`, before any
  session serves a command).
- `Editors::log` and `Editors::hold` are reached only after an account
  call that needs a held session, as the Analysis says.
- `carets_held` is still a public, test-only count on `Application`.
- No test asserts `NoteNotOpen` for a `ResolveCaret` after a purge.

## Risks

- **A note held open loses its log in the sweep.** Would show as the
  second claim's edit answered `ViewOutOfDate`; that test guards it.
- **A leftover the sweep misses** (state for a note keyed somewhere
  the sweep does not collect). Would show as `carets_held` above zero
  after the pass in the first claim's test.
- **A step that refreshes without calling `changed_notes`** — a new
  caller added since this plan. Would show in the assumption check.
