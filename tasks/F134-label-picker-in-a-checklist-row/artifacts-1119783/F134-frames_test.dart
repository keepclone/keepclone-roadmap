import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:keepclone/app_theme.dart';
import 'package:keepclone/core/core_bindings.dart' hide Card;
import 'package:keepclone/notes/editor/note_editor_screen.dart';

import 'notes/editor/note_fixture.dart';
import 'support/fake_core_client.dart';

const _fonts = '~/fvm/versions/3.41.9/bin/cache/artifacts/material_fonts';

Future<void> _load(String family, String file) async {
  final bytes = File('$_fonts/$file').readAsBytesSync();
  final loader = FontLoader(family)
    ..addFont(Future.value(ByteData.sublistView(bytes)));
  await loader.load();
}

const _labels = [
  Label(id: 'l-1', name: 'Groceries', trashed: false, aliases: []),
  Label(id: 'l-2', name: 'Grocery run', trashed: false, aliases: []),
];

Note _note() => checklistOf(
  [
    lineSaying('bread'),
    lineSaying('eggs'),
    lineSaying('butter'),
    lineSaying('milk #gro'),
    lineSaying('apples', checked: true),
    lineSaying('coffee #gro', checked: true),
    lineSaying('rice', checked: true),
  ],
  unchecked: [rowOf(0), rowOf(1), rowOf(2), rowOf(3)],
  checked: [rowOf(4), rowOf(5), rowOf(6)],
  title: 'Shopping',
);

void main() {
  for (final dark in [false, true]) {
    final shade = dark ? 'dark' : 'light';
    testWidgets('frames $shade', (tester) async {
      await _load('Roboto', 'Roboto-Regular.ttf');
      await _load('MaterialIcons', 'MaterialIcons-Regular.otf');
      tester.view.physicalSize = const Size(1080, 2200);
      tester.view.devicePixelRatio = 2.625;
      addTearDown(tester.view.reset);
      final client = FakeCoreClient(
        answering: (command) => switch (command) {
          Command_Note() => Reply.noteRead(note: _note()),
          Command_LabelsMatching() => const Reply.labels(labels: _labels),
          Command_Edit() => const Reply.edited(
            changed: true,
            automatic: false,
            caret: null,
            canUndo: true,
            canRedo: false,
          ),
          _ => const Reply.done(),
        },
      );
      addTearDown(client.close);
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.light,
          darkTheme: AppTheme.dark,
          themeMode: dark ? ThemeMode.dark : ThemeMode.light,
          home: NoteEditorScreen(core: client, noteId: 'note-1'),
        ),
      );
      await tester.pumpAndSettle();
      final app = find.byType(MaterialApp);

      await tester.showKeyboard(find.widgetWithText(TextField, 'milk #gro'));
      await tester.pumpAndSettle();
      await expectLater(app, matchesGoldenFile('F134-$shade-0-unticked.png'));

      await tester.showKeyboard(
        find.widgetWithText(TextField, 'coffee #gro'),
      );
      await tester.pumpAndSettle();
      await expectLater(app, matchesGoldenFile('F134-$shade-1-ticked.png'));
    });
  }
}
