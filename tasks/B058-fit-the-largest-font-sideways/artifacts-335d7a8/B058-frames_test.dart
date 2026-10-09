// Scratch: draws B058's frames for the maintainer. Not a product test.
import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart' hide Card;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:keepclone/app_theme.dart';
import 'package:keepclone/auth/connect_screen.dart';
import 'package:keepclone/auth/devices_screen.dart';
import 'package:keepclone/auth/passphrase_screen.dart';
import 'package:keepclone/auth/recovery_kit_dialog.dart';
import 'package:keepclone/auth/secret_crossing.dart';
import 'package:keepclone/core/core_bindings.dart' hide Card;
import 'package:keepclone/core/core_client.dart';

import 'support/fake_core_client.dart';

const _keyboard = 686.0;

Future<void> _load(String family, List<String> files) async {
  final fonts =
      '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
  final loader = FontLoader(family);
  for (final file in files) {
    final bytes = File('$fonts/$file').readAsBytesSync();
    loader.addFont(Future.value(ByteData.sublistView(bytes)));
  }
  await loader.load();
}

void main() {
  setUpAll(() async {
    await _load('Roboto', ['Roboto-Regular.ttf', 'Roboto-Medium.ttf']);
    await _load('MaterialIcons', ['MaterialIcons-Regular.otf']);
  });

  for (final dark in [false, true]) {
    final shade = dark ? 'dark' : 'light';

    testWidgets('kit $shade', (tester) async {
      await _app(tester, dark, (core) => _Opener(core: core));
      await tester.tap(find.text('open'));
      await tester.pumpAndSettle();
      await _frame(tester, '1-kit-as-it-opens-$shade');
      final dialog = tester.getRect(find.byType(AlertDialog));
      await tester.dragFrom(
        dialog.topCenter + const Offset(0, 24),
        const Offset(0, -2000),
      );
      await tester.pumpAndSettle();
      await _frame(tester, '2-kit-scrolled-to-the-kit-$shade');
    });

    testWidgets('rename $shade', (tester) async {
      await _app(tester, dark, (core) => DevicesScreen(core: core, crossing: _Crossing()));
      await tester.tap(find.text('Pixel 8'));
      await tester.pumpAndSettle();
      for (var frame = 1; frame <= 40; frame++) {
        tester.view.viewInsets = FakeViewPadding(bottom: _keyboard * frame / 40);
        await tester.pump(const Duration(milliseconds: 16));
      }
      await tester.pumpAndSettle();
      await _frame(tester, '9-rename-keyboard-up-$shade');
      await tester.dragFrom(
        tester.getCenter(find.byType(TextField)),
        const Offset(0, -1000),
      );
      await tester.pumpAndSettle();
      await _frame(tester, '9-rename-scrolled-to-save-$shade');
    });

    testWidgets('join $shade', (tester) async {
      await _app(tester, dark, (core) => ConnectScreen(core: core, crossing: _Crossing()));
      await tester.enterText(
        find.ancestor(of: find.text('Server address'), matching: find.byType(TextField)),
        'https://notes.example.com',
      );
      await tester.tap(find.text('Test connection'));
      await tester.pumpAndSettle();
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pumpAndSettle();
      await _frame(tester, '4-join-keyboard-down-$shade');
      for (final (name, label) in [('5-join-api-key-focused', 'API key'), ('6-join-recovery-focused', 'Recovery code')]) {
        tester.view.viewInsets = FakeViewPadding.zero;
        await tester.pumpAndSettle();
        await tester.tap(
          find.ancestor(of: find.text(label), matching: find.byType(TextField)),
          warnIfMissed: false,
        );
        tester.view.viewInsets = const FakeViewPadding(bottom: _keyboard);
        await tester.pumpAndSettle();
        await _frame(tester, '$name-$shade');
      }
    });

    testWidgets('passphrase $shade', (tester) async {
      await _app(tester, dark, (core) => PassphraseScreen(core: core, crossing: _Crossing()));
      await _frame(tester, '7-passphrase-set-$shade');
      await tester.ensureVisible(find.text('Current passphrase'));
      await tester.pumpAndSettle();
      await _frame(tester, '8-passphrase-fields-$shade');
    });
  }
}

Future<void> _frame(WidgetTester tester, String name) async {
  await expectLater(find.byType(MaterialApp), matchesGoldenFile('B058-$name.png'));
}

Future<void> _app(
  WidgetTester tester,
  bool dark,
  Widget Function(CoreClient core) build,
) async {
  tester.view.physicalSize = const Size(2400, 1080);
  tester.view.devicePixelRatio = 2.625;
  tester.view.padding = const FakeViewPadding(top: 63);
  tester.platformDispatcher.textScaleFactorTestValue = 2.0;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
  final core = FakeCoreClient(answering: _answer);
  addTearDown(core.close);
  await tester.pumpWidget(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      home: build(core),
    ),
  );
  await tester.pumpAndSettle();
}

Reply _answer(Command command) => switch (command) {
  Command_Devices() => const Reply.devices(
    devices: [
      Device(id: 'row-1', deviceId: 'device-1', createdAt: '2026-09-01', lastSeenAt: '2026-09-21', current: true),
      Device(id: 'row-2', deviceId: 'device-2', name: 'Pixel 8', createdAt: '2026-09-02', lastSeenAt: '2026-09-20', current: false),
    ],
  ),
  Command_ApiKeys() => const Reply.apiKeys(keys: []),
  Command_Passphrase() => const Reply.passphrase(set_: true),
  Command_ServerInfo() => const Reply.serverDescribed(
    server: ServerDescription(registrationOpen: true, apiVersion: 7, minApiVersion: 7, thisAppApiVersion: 3, tooOld: false),
  ),
  _ => const Reply.done(),
};

final _kit = Reply_RecoveryKit(
  serverUrl: 'https://notes.example.com',
  apiKey: _Handle('kc_7Hq2xV9pLmN4rT8wYb3KcF6jD1sZ0uGeA5oIvQnRtXy'),
  recoveryCode: _Handle('ABCD-EFGH-JKLM-NPQR-STUV-WXYZ'),
);

class _Opener extends StatelessWidget {
  const _Opener({required this.core});
  final CoreClient core;
  @override
  Widget build(BuildContext context) => Scaffold(
    body: Builder(
      builder: (context) => TextButton(
        onPressed: () => unawaited(
          showRecoveryKitDialog(context: context, core: core, crossing: _Crossing(), kit: _kit),
        ),
        child: const Text('open'),
      ),
    ),
  );
}

final class _Handle implements SecretString {
  _Handle(this.plaintext);
  final String plaintext;
  @override
  void dispose() {}
  @override
  bool get isDisposed => false;
}

final class _Crossing implements SecretCrossing {
  @override
  Future<SecretString> of(String text) async => _Handle(text);
  @override
  Future<String> revealed(SecretString secret) async => (secret as _Handle).plaintext;
}
