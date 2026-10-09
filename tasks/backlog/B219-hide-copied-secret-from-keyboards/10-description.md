# Hide a copied passphrase or recovery code from keyboards and clipboard history

# Abstract

A person who reveals a passphrase or recovery code they typed can copy
or cut it, and the app puts it on the clipboard unmarked, so a
keyboard's suggestions and the phone's clipboard history can offer it
back in any app. For example: type a new passphrase, tap the eye,
long-press, `Copy`, and SwiftKey offers that passphrase as a paste in
the next app. The recovery kit's copy gets Android's sensitive mark in
`B059`; the typed fields need the same.

# Context

Read at `3d04d23a`, not seen on a handset.

```yaml
the field:   mobile/lib/auth/widgets/secret_field.dart
             one TextField; the eye flips obscureText (:36, :43, :59)
its users:   connect_screen.dart:340, :347   API key; recovery code or
                                             passphrase
             passphrase_screen.dart:254, :262, :269
                                             current, new, repeat
the pinned SDK (3.41.9, mobile/.fvmrc), widgets/editable_text.dart:
  cutEnabled  :2633   false while obscured, true once revealed
  copyEnabled :2641   the same
  contextMenuButtonItems :3165
                      Copy -> copySelection, Cut -> cutSelection, both
                      Clipboard.setData, which carries no mark
                      Share (shareEnabled :2705) and Android's text
                      actions such as Translate (:3185) are offered on
                      a revealed field too; they hand the text to
                      another app rather than to the clipboard
the doc:     mobile/doc/architecture/auth.md, "Every property of a
             secret field is pinned by hand": "Revealing the field
             gives it a copy action", and Clipboard.setData has no flag
```

The leak is the one `B059` closes for the recovery kit: Android reads
`ClipDescription.EXTRA_IS_SENSITIVE` on a clip, Android 13 and later
hide a marked clip in the system preview, and a keyboard or clipboard
history that reads the mark hides or skips it. `F111`'s handset check
saw SwiftKey offer the unmarked kit back as a paste suggestion.

`B059`'s plan adds `mobile/lib/auth/sensitive_clipboard.dart`, one Dart
function over a method channel of the app's own, and routes a selection
toolbar's Copy and a keyboard's copy shortcut through it. This task
reuses that function and that routing for `SecretField`, which is in the
same slice; it adds no channel of its own. That is why it depends on
`B059`.

**Keep.** Google Keep has no secret field of its own: it signs in
through the phone's Google account, and nothing typed in it is a key.
The reference here is Android's guidance, which asks an app to mark a
copied password or other secret as sensitive.

**Milestone.** Proposed: `v4`, whose goal includes finishing the
surfaces of the app. It does not go to `v2.1`: it loses no data and
blocks no task there, and copying a typed secret is a step the person
takes on purpose, after revealing it. It is small once `B059` has
landed, which the lead may weigh.

# Open questions

1. Share and Android's text actions (Translate and the like) are
   offered on a revealed secret field and hand the secret to another
   app. Remove them from `SecretField`, or leave them as Flutter builds
   them? A default to put up for veto: remove them; a secret field has
   no reason to share what was typed.
2. Should a revealed secret field offer Copy and Cut at all? The person
   typed the text, so copying it is rarely needed; removing both closes
   the leak without the mark. `auth.md` argues the kit keeps its copy
   button because mistyping a 24-character code is a real failure; that
   argument is about reading a code off the screen, not about one
   already typed.

# Goal

Whatever the app lets a person copy or cut out of a revealed secret
field reaches the clipboard marked sensitive, so a keyboard or clipboard
history that honours Android's mark neither offers it back nor keeps
it, and the docs say what still sees it.

# Acceptance Criteria

- In a revealed `SecretField`, the toolbar's Copy and Cut and a
  keyboard's copy and cut shortcuts each put the selection on the
  clipboard through `B059`'s function, with the sensitive extra set;
  none of them goes through Flutter's `Clipboard.setData`. Cut still
  removes the selection from the field.
- A copy the platform refuses leaves the field as it was and writes a
  log line that carries no part of what was typed.
- Widget tests over the connect and passphrase screens' fields show
  each copy path reaching the sensitive channel and nothing reaching
  `Clipboard.setData`, red on the tree before the change.
- The answer to each open question is in the field and in the result.
- `mobile/doc/architecture/auth.md`'s secret-field section says the
  copy is marked, and what the mark does and does not stop.
- No new dependency. `cd mobile && fvm flutter analyze` and
  `fvm flutter test` are clean.
- On a handset with SwiftKey (Android 13 or later): a passphrase copied
  out of a revealed field is not offered as a paste suggestion, or the
  result records what the keyboard did with the mark.

# Evidence

- `mobile/lib/auth/widgets/secret_field.dart` at `3d04d23a`
- The pinned SDK's `widgets/editable_text.dart:2633-2646`, `:2705`,
  `:3165-3185`
- `mobile/doc/architecture/auth.md`, the secret-field section
- `B059`'s description and plan; `F111`'s by-hand check 4 (Galaxy S23,
  SwiftKey), which saw the unmarked kit offered back
- Reported by `B059`'s preparer
