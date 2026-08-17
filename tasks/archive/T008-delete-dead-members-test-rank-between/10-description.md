# Delete dead members and test rankBetween

# Abstract

A dead constructor parameter, and an untested ordering primitive

# Context

SyncRepository takes a device id and keeps it in a field no query reads - a
leftover from when the log carried one, which ADR-0012 removed. It is
threaded in from main.dart through App, so nothing along that path reads it
either.

rankBetween is cited by ADR-0015 as the implementation of manual note
ordering and has neither a caller nor a test. v4 builds ordering on top of
it, so the test comes first.

Writing that test showed the documented precondition is not a style rule:
nothing sorts strictly between a string and that same string plus an 'a',
and handed such a pair the function answers above its own upper bound
instead of saying so. Its own doc example, `rankBetween('a', 'aa')`, is that
case. An out-of-order rank would sync to every device in the account before
anyone saw it, so the primitive should refuse the input.

DeviceNameRepository.watchNames was listed here as dead and is not:
DeviceNameService.watchNames calls it. What has no caller is the service
method - the stream form of the `names()` that devices_screen.dart already
reads once into setState. That is the shape the screen takes when T013 gives
it a cubit, and what an account UI that lists the devices needs. It stays,
for the same reason trash/restore/watchTrash and the vault's passphrase
methods do: built below the UI line, ahead of the screen that consumes it.

# Goal

Delete SyncRepository.deviceId and everything that exists only to feed it.
Keep watchNames on both the repository and the service, together with
trash/restore/watchTrash and KeyringVault.withPassphrase /
withoutPassphrase. Give rankBetween a property test, and make it enforce
the precondition that test exposed.

# Acceptance Criteria

- SyncRepository.deviceId is gone, together with the App parameter and the
  main.dart argument that carried it there. The device id itself survives:
  enrolment still sends it and the key-value row still holds it.
- watchNames, trash/restore/watchTrash and KeyringVault.withPassphrase /
  withoutPassphrase remain: later screens and tasks use them.
- rankBetween has a property test covering strict betweenness, repeated
  insertion at one position, and both boundary cases.
- rankBetween throws ArgumentError for a bound ending in 'a' rather than
  answering out of order, and its doc comment gives the reason and holds
  the invariant in its own examples.

# Evidence

- architecture-and-drift-review.md E1/F2 - its watchNames finding is wrong,
  see Context
- rank_between.dart:39 - no caller, no test
- sync_repository.dart:15-18, app.dart:41/50/135, main.dart:48
- device_name_service.dart:29 calls the repository method the review called
  dead
- ADR-0012 "No device id", ADR-0015
