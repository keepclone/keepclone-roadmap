# Plan: U019

**The Keep check is done (RFC021, 2026-10-17): outcome (a), with the
list note discarded.** Keep keeps a note holding only "• ", "- " or
"1. ", and discards a new checklist of empty items, as this app does.
The plan runs "Under (a)"; the (b) sketch stays below as the sizing it
was and is not taken.

## Open to veto

The whole task was one question for the maintainer: look at Keep once,
then pick (a) or (b). The rows below were the defaults this plan took
for each Keep outcome; the look settled it on (a).

### The Keep check (about one minute, on a phone)

```yaml
plain note, star:
  do:   tap + (new note). In the body type a star and a space: "* ".
        Press back.
  look: 1. after the space, is it still "*", or a dot "•"?
        2. after back, is there a card in the list, and does Keep say
           "Empty note discarded"?
plain note, dash:
  do:   the same with a dash and a space: "- ". Press back.
  look: the same two things.
list note, one empty item:
  do:   tap the new-list button (the checkbox icon). Leave the one
        empty item as it is. Press back.
  look: a card, or "Empty note discarded"?
```

Keep's list notes are a separate kind (checkbox items). This app has
no such kind: a list is a note with checkboxes shown, and markers are
not read while they show, so the list check is only about an empty row.

### Outcomes, and what follows

```text
Keep, plain note          choice  work
------------------------  ------  ------------------------------------
"* " and "- " both kept   (a)     mobile docs only (editor.md, ~10
  as a card                       lines). No code, no core message.
                                  No slot: a doc pass.
"* " and "- " both        (b)     core + mobile, one Note message
  discarded                       field, one Flutter regeneration,
                                  ~16 Dart test files touched by the
                                  new field. Medium: needs a slot.
"• " discarded, "- "      (b),    as above; the core's blank rule
  kept (or the reverse)   narrow  counts only the marker Keep
                                  discards.

Keep, list note           work
------------------------  ------------------------------------------
empty item discarded      none: this app already discards it
empty item kept           shell only, small: a new note with
                          checkboxes shown is kept. The "still
                          discarded" criterion flips. No message.
```

### Defaults, open to veto

```yaml
- question: which outcome is expected?
  default: (a), and the list note discarded
  why: Keep's body is plain text; its markers are characters in it,
    and Keep discards a note with no text. Not checked - an
    expectation, not a fact.
- question: under (b), where does "blank" come from?
  default: a yes/no field on the Note read the shell already sends on
    the way out
  why: a new command needs a new reply type too; the read is there.
- question: under (b), what does the core's "blank" cover?
  default: everything - title, body and pictures; the shell drops its
    own trims
  why: one rule in one place; the shell asks, it does not judge.
- question: under (b), which markers make a line blank?
  default: exactly the core's grammar - "• ", "* ", "- ", "N. " after
    spaces, only while checkboxes are hidden
  why: a second list of markers is the copy D4 exists to prevent.
- question: under (b), is whitespace still not content?
  default: yes
  why: unchanged from B121.
- question: under (b), when does the shell read?
  default: every drawn new note is read before CloseNote
  why: the fields cannot tell "• " from a word, so the shortcut "has
    words, skip the read" cannot stand.
```

## Analysis

```yaml
conversion: the core. keepclone-document marker.rs becomes_bullet;
  the automatic commit in session.rs (document.md, "Markers").
  The line's text becomes "• "; no attribute marks it.
grammar: marker.rs LineMarker::of and LineMarker::is_whole already
  answer "this line is spaces and one marker".
discard: the shell. open_note_editor.dart leave():
  _holdsNoWords trims the fields; anything left keeps the note
  without a read. Otherwise _readHoldsNothing reads the core and
  trims title and body text the same way, then CloseNote, then Trash.
core emptiness: model.rs Note::is_empty (spaces count as characters),
  used by Session::is_empty; carried by no message.
message: keepclone-core application/messages.rs `Note`; regenerated
  into mobile/packages/keepclone_core.
old client: frontend note_content.dart holdsContent; an empty
  AppFlowy bullet block trimmed to nothing and was discarded.
```

## Implementation Strategy

### Under (a) - the expected outcome

Docs only. The discard paragraph in `mobile/doc/architecture/editor.md`
("A new note's pictures are read before it is closed, after the pick
answers") already says "A list marker is text on the line and keeps the
note". Add, next to it: Keep keeps such a note too (as checked in this
task); the old client discarded an empty bullet because its bullet was
a block with no text, where a marker here is characters on the line;
and judging it empty would need the marker grammar, which is not in
Dart. Write it as a comparison, not as history.

### Under (b) - a sketch, not a plan

Prepare again before executing if (b) is chosen; this is only enough
to size it.

```yaml
core:
  keepclone-document: a blank read on Note - no title or only spaces,
    no picture, every line only spaces or spaces and one whole marker
    (marker.rs), markers read only while checkboxes are hidden.
    Reconcile with Note::is_empty (rename or replace; one name).
  keepclone-core: `blank: bool` on messages.rs Note, with its doc
    comment, filled by the editor read; document.md reads list and
    application-api.md say it.
  binding: regenerate mobile/packages/keepclone_core (doc/toolbox.md).
mobile:
  open_note_editor.dart leave(): read every drawn new note before
    CloseNote and decide by `blank`; _holdsNoWords and the trims go.
  every Dart construction of Note gains the field (the trap "A field
    renamed in Rust is a Dart analyzer error at every call site").
  editor.md: the discard section rewritten to the new rule.
tests: core - a note of only a marker is blank, a marker and a
  character is not, a marker under shown checkboxes is not; shell -
  discarded with "Empty note discarded"; B121's test inverted.
```

Rejected shape: `CloseNote` trashing a blank note itself. It moves the
discard notice and the refusal handling into the core for one rule,
and every way out already depends on `CloseNote` doing one thing.

## Files to Modify (under (a))

- `mobile/doc/architecture/editor.md` - the sentence above, in the
  discard paragraph.
- The task's own `10-description.md` - the choice under Context, as
  `Decided: ...`; the question removed from `# Open questions`.

## Task Checklist (under (a))

1. Copy what Keep did, from `10-description.md`'s Keep section, into
   `50-result.md`.
2. Add the comparison to `editor.md`'s discard paragraph.
3. Keep differed from this app in none of the checks, so
   `doc/differences-from-keep.md` gains nothing.

## Boundaries

- No code under (a): not `open_note_editor.dart`, not the core.
- B121's test "a list marker alone is a character, and keeps a new
  note" stays under (a).
- No marker grammar in Dart, under either outcome (`editor.md`, "not
  in Dart").
- The checklist discard ("a new checklist whose rows are empty or
  spaces ... is discarded") does not change unless Keep's list check
  says so.
- Whitespace stays no content (B121), under either outcome.

## Definition of done

```yaml
product checks:
  (a): none from a toolchain; the pre-commit hook's doc checks
  (b): cd core && cargo fmt --check; cargo clippy --all-targets
       -- -D warnings; cargo test; the Flutter binding regeneration
       (doc/toolbox.md); cd mobile && fvm dart format .;
       fvm flutter analyze; fvm flutter test
assumptions about the tree:
  - the discard is decided only in open_note_editor.dart leave(),
    _holdsNoWords and _readHoldsNothing
  - "• " is written only by the core's automatic commit (marker.rs
    becomes_bullet); the shell never writes it
  - no message carries Note::is_empty to a shell
  - the shell has no new-list entry; a list is made by showing
    checkboxes in the editor
```

## Risks

- Keep may convert "* " differently from this app (for example, not at
  all). That does not change the discard question, but it is a
  difference the result should name for `differences-from-keep.md`.
- Under (b), a fake that answers `blank` by trimming hides a marker
  case; the shell's discard test has to hand the fake a note the core
  would call blank.
