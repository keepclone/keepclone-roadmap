// Scratch: the frames for the maintainer (L1, L2). Never under mobile/;
// copied into mobile/test only to run, with --update-goldens, then
// removed again.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:keepclone/app_theme.dart';
import 'package:keepclone/auth/account_screen.dart';
import 'package:keepclone/auth/devices_screen.dart';
import 'package:keepclone/auth/secret_crossing.dart';
import 'package:keepclone/core/core_bindings.dart';

import 'support/fake_core_client.dart';

const _fonts = '~/fvm/versions/3.41.9/bin/cache/artifacts/material_fonts';

Future<void> _load(String family, List<String> files) async {
  final loader = FontLoader(family);
  for (final file in files) {
    final bytes = File('$_fonts/$file').readAsBytesSync();
    loader.addFont(Future.value(ByteData.sublistView(bytes)));
  }
  await loader.load();
}

final class _NoCrossing implements SecretCrossing {
  @override
  Future<SecretString> of(String text) => throw UnimplementedError();

  @override
  Future<String> revealed(SecretString secret) => throw UnimplementedError();
}

Reply _answer(Command command) => switch (command) {
  Command_Passphrase() => const Reply.passphrase(set_: true),
  Command_Settings() => const Reply.settings(
    settings: Settings(
      account: AccountSettings(
        snapshotCadenceSeconds: 60,
        recoveryKitSaved: true,
      ),
      device: DeviceSettings(
        noteSort: ViewSort.manual(),
        noteLayout: NoteLayout.grid,
      ),
    ),
  ),
  Command_Devices() => const Reply.refused(failure: Failure.offline()),
  _ => const Reply.done(),
};

Future<void> _pump(WidgetTester tester, bool dark, Widget screen) async {
  await _load('Roboto', ['Roboto-Regular.ttf', 'Roboto-Medium.ttf']);
  await _load('MaterialIcons', ['MaterialIcons-Regular.otf']);
  tester.view.physicalSize = const Size(1080, 2200);
  tester.view.devicePixelRatio = 2.625;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      home: screen,
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  for (final dark in [false, true]) {
    final shade = dark ? 'dark' : 'light';

    testWidgets('the Sign out question, $shade', (tester) async {
      final client = FakeCoreClient(answering: _answer);
      addTearDown(client.close);
      await _pump(
        tester,
        dark,
        AccountScreen(core: client, crossing: _NoCrossing()),
      );
      await tester.scrollUntilVisible(find.text('Sign out'), 100);
      await tester.tap(find.text('Sign out'));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('T063-$shade-sign-out-question.png'),
      );
    });

    testWidgets('the devices panel offline, $shade', (tester) async {
      final client = FakeCoreClient(answering: _answer);
      addTearDown(client.close);
      await _pump(
        tester,
        dark,
        DevicesScreen(core: client, crossing: _NoCrossing()),
      );
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('T063-$shade-devices-could-not-be-read.png'),
      );
    });
  }
}
