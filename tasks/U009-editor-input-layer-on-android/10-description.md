# Prove one text field over the core's body on an Android keyboard

# Abstract

ADR-0039 r12 on a real soft keyboard: one `TextField` over the core's
session under composition and autocorrect, a remote edit landing
mid-composition, and a field per line with checkboxes shown; out comes a
go or a revision of r12.

# Context

The last spike ahead of F100's gate; F100 carries the map. ADR-0039 r7
leaves the input layer to each shell and r12 says what it is on Flutter:
one text field over the note's body while checkboxes are hidden, so
selection, composition and spellcheck are the platform's own, and one
field per line while they are shown, as Keep's selection stops at a
checklist line. The playground proved the core's half in a browser —
and it proved it with composition switched off: `app.js` sets
`spellcheck="false"` and `preventDefault`s every `beforeinput`, so one
keystroke is one operation and no input method ever holds a region.
Nobody has put a soft keyboard in front of the core.

What makes it a question: a Flutter text field reports a new
`TextEditingValue`, not an operation, so the shell has to diff it into
`insert_text` and `delete_text`; an input method holds a composing
region and rewrites it, and autocorrect replaces a word that is already
in the document; the core counts Unicode scalar values where Dart counts
UTF-16 units; marks and headings come back as spans the controller has
to paint through `buildTextSpan`; and a second device's edit can land
while a composition is open, which moves the offsets the keyboard thinks
it holds. F100's headline criterion — a second device's edit lands in
the open editor — stands or falls here.

It builds on U007 for the Android build chain and on U008 for the
bridge, whose throwaway branch already carries the actor thread, the
typed DTOs, the event stream and a second device in process. U008's
editor screen renders the note read-only beside a separate "type into
the note" field; making that one real text field over the body is the
whole of this task.

**The instrument is the emulator, and the phone is a checklist.** There
is no physical device on this machine (`adb devices` is empty) and one
emulator, `S23_API_36`. Its image is `google_apis_ps16k` (x86_64, API
36) and it ships **Gboard** — `com.google.android.inputmethod.latin`
15.1.08, preloaded as a system app, the only IME and the default — so
composing regions, autocorrect, the suggestion strip and glide typing
are all real there. What the emulator cannot answer is written into the
plan and leaves the spike as a short checklist the maintainer runs by
hand from the APK it produces.

## Settled in preparation, 2026-09-20 (each open to veto)

- **The scripted run is fixed** in the plan: thirteen scenarios over
  typing, autocorrect, the suggestion strip, glide input, emoji and
  grapheme clusters, marks, returns and joins, a remote edit in three
  positions relative to the composing region, and the checklist's
  per-line fields. CJK and dictation move to the phone checklist: this
  image has a Play Store stub only, so no Gboard language pack can be
  downloaded and no account is signed in.
- **A remote edit is applied at once, never held.** The core has
  already taken the import; holding it would hold only the render, and
  the field would then be showing a document that no longer exists. The
  caret comes back by `anchor`/`resolve`, and what the keyboard does to
  its composing region is recorded rather than prevented.
- **The per-line fields are the same input layer**, not a second one:
  the same mapping, the same core session and the same undo, with a
  controller and a focus node per line and `caret_moved()` on every
  focus change.

# Goal

The editor tasks of F100 start from a known-good input layer, or
ADR-0039 r12 is revised before they are written.

# Acceptance Criteria

- On the emulator's Gboard, a single text field over a core session
  survives the scripted run with the document equal to what was typed,
  including an astral-plane character and a multi-scalar grapheme
  cluster.
- Bold, italic, underline and the two headings render from the core's
  spans, and toggling a mark over a selection round-trips.
- A remote edit landing during an open composition loses nothing on
  either side; what the user sees is recorded, beside what Keep shows.
- Checkboxes shown: one field per line, return and backspace at a line's
  edge map to the core's split and join, and focus follows.
- The spike leaves a debug APK carrying the `arm64-v8a` library and a
  numbered checklist of what only the maintainer's phone can answer.
- The result is a go, or a proposed revision of ADR-0039 r12 with what
  was seen; the mapping code is named as ready to keep or as thrown away.

# Evidence

- ADR-0039 r7, r12; `core/doc/architecture/document.md`
- `core/playground/www/app.js`, the code point to UTF-16 mapping done by
  hand, with composition suppressed
- Keep on Android, checked on the maintainer's phone for the
  remote-edit case
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
- U007 and U008's results: the build chain, the emulator's traps, the
  bridge's cost per keystroke
