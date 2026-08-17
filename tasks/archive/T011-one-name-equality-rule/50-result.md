# Commit

```text
feat(frontend): decide names are the same by the rule they sort by

Label names sorted through name_order.dart, which folds case and accents,
and matched through toLowerCase() in two other places. So "Strasse" and
"Straße" appeared side by side in every list and still counted as two
labels: typing one when the other existed minted a second id, and two
devices that each created one never collapsed them.

namesMatch(a, b) now sits beside compareNames and asks what that
comparison's primary key asks -- do the names fold alike. It is not
compareNames(a, b) == 0, which goes on to break a fold tie with the
originals so the order stays total, and therefore separates exactly this
pair. LabelIndex.findByName and LabelService._collapseDuplicateNames both
ask it, so the lookup that reuses an id and the pass that collapses
duplicates now agree with the order they are displayed in.

Behaviour change: an account may already hold two labels that now count
as one -- created under the old case-only rule, or by two devices offline.
The next labels record applied collapses them, whichever device it comes
from and whatever it contains, because the pass reads the whole label set
rather than the entries the record brought. The older entry wins, ties
broken by id, so every device reaches the same answer; the loser becomes
an alias rather than a deletion, so notes carrying it still resolve.

Implements T011.
```

# Summary

One rule decides both ordering and equality for user-typed names. The rule
is the fold `compareNames` already sorted by — case and accents removed,
`ß` expanded to `ss` — exposed as `namesMatch(a, b)` beside it.

The defect was invisible in English and obvious in German: a list ordered
by the fold puts "Strasse" and "Straße" adjacent, and an equality that only
lower-cased counted them as two labels. Both call sites the task names now
go through the shared rule.

`fvm flutter analyze` is clean. `fvm flutter test`: **604 passed, 9
skipped**, against 592 / 9 before — the same 592, plus the twelve added
here. No wire change, no schema change, no migration.

# Changes

**`frontend/lib/core/util/name_order.dart`**

`namesMatch(a, b)` — `_fold(a) == _fold(b)`, sharing the private fold with
the comparator. Its doc says what it is not: `compareNames(a, b) == 0` is
stricter, because the comparator breaks a fold tie with the originals so
the order is total, and so returns non-zero for the pair this joins. It
does not trim, because the comparator does not either — a trimming equality
would put " work" and "work" together while the order kept them apart,
which is the same disagreement in a new place. Typed input is trimmed at
the call site.

**`frontend/lib/notes/domain/label_index.dart`**

`findByName` asks `namesMatch` against each entry's display name. It skips
entries that have none — merged and purged ones — so they still answer to
nothing, not even to the empty string; the old `displayName?.toLowerCase()
== wanted` gave that for free through the null, and folding `?? ''` would
have quietly lost it.

**`frontend/lib/notes/domain/label_service.dart`**

`_collapseDuplicateNames` groups through `_groupsSharingAName`, one pass
over `LabelIndex.active`: names that match cannot be separated by a name
that does not, because the list is ordered by the same rule, so a group
ends where the next name stops matching. That is why there is no public
folded-name key — one would invite callers to compare folds by hand and
skip `namesMatch`. The winner rule is unchanged, lifted out as
`_oldestFirst`: oldest first, ties broken by id, total so that two devices
cannot alias into each other and never settle.

**`frontend/doc/architecture.md`**

The label section described the sort and said nothing about equality. It
now says the same fold decides both, names `findByName` and the collapse as
the two places that ask, warns that `compareNames(a, b) == 0` is not the
test, and records that the collapse is also the migration for an account
holding both spellings already.

# Tests

Twelve added, all passing:

**`test/core/name_order_test.dart`** (5) — the two spellings are one name
*and* still sort adjacent, which is the coupling the pair exists for; case
and accents fold, in German and Polish as well as plain ASCII; different
names do not match; `compareNames(a, b) == 0` is not the test for the same name;
whitespace is not trimmed.

**`test/notes/label_index_test.dart`** (4) — a name is found whatever its
case, and after trimming; an accent does not make a second label; a trashed
name is found, so restoring beats duplicating; an entry with no name
answers to nothing, not even to `""`.

**`test/notes/label_service_test.dart`** (3) — a spelling differing only by
accent is the same label, so `create` refuses it and `idForName` returns
the existing id; renaming onto another spelling is refused; **two spellings
an older build allowed collapse on the next record**. That last one is the
acceptance criterion about the merge path: it seeds both rows through
`LabelRepository.writeAll` — the account that already has them, which
`create` now refuses — and then applies a record carrying an *unrelated*
label, which is what proves the collapse reads the whole set rather than
the arriving entries. The older entry wins; the loser resolves to it.

Nothing existing needed changing, which is the useful signal: no test was
asserting the old case-only rule.

# Documentation

`frontend/doc/architecture.md`, in the same pass — see Changes.

No ADR is affected. None decides name equality; ADR-0018 decides the label
states and the union merge this rides on, and both are untouched.

# Follow-up

- **`labels_screen.dart:211` filters with `toLowerCase().contains()`.** A
  substring search rather than an equality test, so it is not one of this
  task's call sites, but it means typing "strasse" does not find "Straße"
  in the label maintenance list. Folding it needs the fold exposed, or a
  `nameContains` beside `namesMatch` — a design decision rather than a
  rename, which is why it is not swept in here.
- **B008** sorts note titles in SQL, where a Dart comparator cannot reach.
  Unchanged by this, and still the one place a list of user-typed text is
  ordered without the shared rule.
