// Scratch: draws B061's frames. Copied into mobile/test/ only to run,
// then moved to the task directory; never committed.
import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:keepclone/app_theme.dart';
import 'package:keepclone/auth/devices_screen.dart';
import 'package:keepclone/auth/passphrase_screen.dart';
import 'package:keepclone/auth/secret_crossing.dart';
import 'package:keepclone/core/core_bindings.dart' hide Card;
import 'package:keepclone/core/core_sync.dart';
import 'package:keepclone/sync/copy_review_screen.dart';
import 'package:keepclone/sync/sync_presence.dart';
import 'package:keepclone/sync/sync_screen.dart';

import 'support/fake_core_client.dart';
import 'sync/covering_run.dart';
import 'sync/status_fixture.dart';

const _fonts = '~/fvm/versions/3.41.9/bin/cache/artifacts/material_fonts';
const _side = String.fromEnvironment('B061_SIDE');

Future<void> _load(String family, String file) async {
  final bytes = File('$_fonts/$file').readAsBytesSync();
  final loader = FontLoader(family)
    ..addFont(Future.value(ByteData.sublistView(bytes)));
  await loader.load();
}

Future<void> _phone(WidgetTester tester, {bool sideways = false}) async {
  await _load('Roboto', 'Roboto-Regular.ttf');
  await _load('MaterialIcons', 'MaterialIcons-Regular.otf');
  final bars = sideways
      ? const FakeViewPadding(top: 63, right: 126)
      : const FakeViewPadding(top: 63, bottom: 126);
  tester.view
    ..physicalSize = sideways ? const Size(2340, 1080) : const Size(1080, 2340)
    ..devicePixelRatio = 2.625
    ..padding = bars
    ..viewPadding = bars;
  addTearDown(tester.view.reset);
}

/// The app with a dark band over each system bar's strip, so the frame
/// shows what the phone would draw over.
Widget _app(Widget home) => MaterialApp(
  theme: AppTheme.light,
  debugShowCheckedModeBanner: false,
  builder: (context, child) {
    final bars = MediaQuery.paddingOf(context);
    const band = Color(0xCC000000);
    return Stack(
      children: [
        child!,
        Positioned(
          top: 0,
          left: 0,
          right: 0,
          height: bars.top,
          child: const ColoredBox(color: band),
        ),
        Positioned(
          bottom: 0,
          left: 0,
          right: 0,
          height: bars.bottom,
          child: const ColoredBox(color: band),
        ),
        Positioned(
          top: 0,
          bottom: 0,
          right: 0,
          width: bars.right,
          child: const ColoredBox(color: band),
        ),
      ],
    );
  },
  home: home,
);

Future<void> _toTheEnd(WidgetTester tester, {bool settle = true}) async {
  final page = tester.state<ScrollableState>(find.byType(Scrollable).first);
  do {
    page.position.jumpTo(page.position.maxScrollExtent);
    settle ? await tester.pumpAndSettle() : await tester.pump();
  } while (page.position.pixels < page.position.maxScrollExtent);
}

Future<void> _frame(WidgetTester tester, String name) => expectLater(
  find.byType(MaterialApp),
  matchesGoldenFile('B061-$_side-$name.png'),
);

final class _Handle implements SecretString {
  @override
  void dispose() {}

  @override
  bool get isDisposed => false;
}

final class _Crossing implements SecretCrossing {
  @override
  Future<SecretString> of(String text) async => _Handle();

  @override
  Future<String> revealed(SecretString secret) async => '';
}

Device _device(int n, {bool current = false}) => Device(
  id: 'row-$n',
  deviceId: 'device-$n',
  name: current ? null : ['Pixel 8', 'Work tablet'][n % 2],
  createdAt: '2026-09-0$n',
  lastSeenAt: '2026-09-2$n',
  current: current,
);

const _notice = Notice(
  noteId: 'note-1',
  copyId: 'copy-1',
  cause: NoticeCause.horizon,
);

Future<SyncPresence> _presence(
  WidgetTester tester,
  FakeCoreClient core,
) async {
  final presence = SyncPresence(core: core, syncNow: core.syncNow);
  addTearDown(core.close);
  addTearDown(presence.dispose);
  await presence.readStatus();
  await presence.readNotices();
  return presence;
}

FakeCoreClient _reviewCore(Map<String, Note> notes) => FakeCoreClient(
  answering: (command) => switch (command) {
    Command_Status() => Reply.status(status: aStatus(lastSyncedAt: 1)),
    Command_Notices() => const Reply.notices(notices: [_notice]),
    Command_Schedule() => const Reply.schedule(
      schedule: Schedule(passInFlight: false),
    ),
    Command_OpenNote(:final noteId) when !notes.containsKey(noteId) =>
      Reply.refused(failure: Failure.noSuchNote(noteId: noteId)),
    Command_Note(:final noteId) => Reply.noteRead(note: notes[noteId]!),
    _ => const Reply.done(),
  },
);

Future<void> _pushReview(WidgetTester tester, SyncPresence presence) async {
  await tester.pumpWidget(_app(const Scaffold()));
  unawaited(
    tester
        .state<NavigatorState>(find.byType(Navigator))
        .push(
          MaterialPageRoute<void>(
            builder: (_) =>
                CopyReviewScreen(presence: presence, notice: _notice),
          ),
        ),
  );
  await tester.pumpAndSettle();
}

void main() {
  for (final hasOne in [false, true]) {
    final name = hasOne
        ? 'passphrase-has-one-portrait-end'
        : 'passphrase-portrait-end';
    testWidgets(name, (tester) async {
      await _phone(tester);
      final core = FakeCoreClient(
        answering: (command) => switch (command) {
          Command_Passphrase() => Reply.passphrase(set_: hasOne),
          _ => const Reply.done(),
        },
      );
      addTearDown(core.close);
      await tester.pumpWidget(
        _app(PassphraseScreen(core: core, crossing: _Crossing())),
      );
      await tester.pumpAndSettle();
      await _toTheEnd(tester);
      await _frame(tester, name);
    });
  }

  testWidgets('devices-sideways', (tester) async {
    await _phone(tester, sideways: true);
    final core = FakeCoreClient(
      answering: (command) => switch (command) {
        Command_Devices() => Reply.devices(
          devices: [_device(1, current: true), _device(2), _device(3)],
        ),
        Command_ApiKeys() => const Reply.apiKeys(
          keys: [
            ApiKey(id: 'key-1', createdAt: '2026-09-02'),
            ApiKey(
              id: 'key-2',
              createdAt: '2026-09-05',
              lastUsedAt: '2026-09-06',
            ),
          ],
        ),
        _ => const Reply.done(),
      },
    );
    addTearDown(core.close);
    await tester.pumpWidget(
      _app(DevicesScreen(core: core, crossing: _Crossing())),
    );
    await tester.pumpAndSettle();
    await _toTheEnd(tester);
    await _frame(tester, 'devices-sideways');
  });

  testWidgets('review-largest-font-end', (tester) async {
    await _phone(tester);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    final core = _reviewCore({'copy-1': aNote(body: 'only mine')});
    final presence = await _presence(tester, core);
    await _pushReview(tester, presence);
    await _toTheEnd(tester);
    await _frame(tester, 'review-largest-font-end');
  });

  testWidgets('review-sideways', (tester) async {
    await _phone(tester, sideways: true);
    final core = _reviewCore({
      'copy-1': aNote(body: 'mine, typed on the train'),
      'note-1': aNote(body: 'theirs, typed at home'),
    });
    final presence = await _presence(tester, core);
    await _pushReview(tester, presence);
    await _frame(tester, 'review-sideways');
  });

  testWidgets('sync-portrait-end', (tester) async {
    await _phone(tester);
    final core = FakeCoreClient(
      answering: (command) => switch (command) {
        Command_Status() => Reply.status(status: aStatus(lastSyncedAt: 1)),
        Command_Notices() => const Reply.notices(notices: []),
        Command_Schedule() => const Reply.schedule(
          schedule: Schedule(passInFlight: false),
        ),
        Command_HeldRows() => Reply.heldRows(
          held: [
            for (var row = 0; row < 8; row++)
              aHeldRow(recordId: 'abcdef0$row'),
          ],
          quarantined: const [],
        ),
        _ => const Reply.done(),
      },
    );
    final presence = await _presence(tester, core);
    await tester.pumpWidget(
      _app(SyncScreen(presence: presence, runCovered: justRun)),
    );
    await tester.pump();
    await tester.pump();
    await _toTheEnd(tester, settle: false);
    await _frame(tester, 'sync-portrait-end');
  });
}
