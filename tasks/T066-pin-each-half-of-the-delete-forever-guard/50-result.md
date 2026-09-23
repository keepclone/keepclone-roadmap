# Result

## Commit

```
test(notes): pin each half of the trash's delete-forever guard alone

The one second-tap test passed with either half removed: its second
tap came after the buttons were drawn off. One test now fails without
the handler's busy check, and one without the drawn-off button.

Closes T066
```

## Summary

The trash's Delete-forever guard has two halves. One is `_once`'s busy
check in `TrashActions`. The other is `_TrashMasonry` giving a null
`onPressed` while busy. Each now has a test that fails when that half
alone is removed.

The handler half cannot be reached by a tap. The first question's route
push makes the Navigator absorb pointers until the next frame, so the
test calls the list's handler twice in one frame (see 40-log.md).

## Changes

- `mobile/test/notes/list/trash_view_test.dart`
  - "a second Delete forever that reaches the handler while the first is
    out asks nothing and sends nothing more": calls
    `TrashView.onDeleteForever` twice, then checks there is one question
    and one `DeleteForever`.
  - "while one Delete forever is out, every other is drawn off": replaces
    the old second-tap test. It keeps that test's tap and its checks, and
    adds a null-`onPressed` check on the other card's button.

## Tests

- `fvm dart format .`: 0 changed.
- `fvm flutter analyze`: no issues.
- `fvm flutter test`: 1073 passed.
- Each mutation was seen red on its own (40-log.md).

## Documentation

No docs changed. The Navigator behaviour is about the tests, not a trap
in production code. The test's comment records it where the next reader
will look.

## Follow-up

None.
