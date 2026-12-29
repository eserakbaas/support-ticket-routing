import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:destek_app/main.dart';
import 'package:destek_app/screens/settings_screen.dart';
import 'package:destek_app/services/api_service.dart';

void main() {
  testWidgets('Ana ekran öğeleri görüntüleniyor', (tester) async {
    await tester.pumpWidget(const DestekApp());

    expect(find.text('Yeni Destek Talebi'), findsOneWidget);
    expect(find.text('Yönlendir'), findsOneWidget);
    expect(find.text('Sınıflandırma modeli'), findsOneWidget);
    expect(find.text('Logistic Regression'), findsOneWidget);
  });

  testWidgets('Uygulama koyu temayı ve siyah arka planı kullanıyor', (
    tester,
  ) async {
    await tester.pumpWidget(const DestekApp());

    final context = tester.element(find.text('Yeni Destek Talebi'));
    final theme = Theme.of(context);

    expect(theme.brightness, Brightness.dark);
    expect(theme.scaffoldBackgroundColor, Colors.black);
  });

  testWidgets('Metin alanlarına Türkçe karakterlerle doğrudan yazılabiliyor', (
    tester,
  ) async {
    await tester.pumpWidget(const DestekApp());

    // Text is typed into the fields as if using the system keyboard,
    // including Turkish characters.
    final adAlani = find.byType(TextFormField).first;
    final mesajAlani = find.byType(TextFormField).last;
    await tester.enterText(adAlani, 'Şöhret İnce');
    await tester.enterText(mesajAlani, 'Çüğöş: kartım kayboldu');

    expect(
      tester.widget<TextFormField>(adAlani).controller!.text,
      'Şöhret İnce',
    );
    expect(
      tester.widget<TextFormField>(mesajAlani).controller!.text,
      'Çüğöş: kartım kayboldu',
    );
  });

  testWidgets('Ayarlar ekranı API adresini kaydediyor', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await ApiService.loadSavedBaseUrl();
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: TextButton(
              onPressed: () => Navigator.of(
                context,
              ).push(MaterialPageRoute(builder: (_) => const SettingsScreen())),
              child: const Text('Ayarları aç'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Ayarları aç'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.byKey(const Key('apiBaseUrlField')),
      'http://192.168.1.25:8000/',
    );
    await tester.tap(find.byKey(const Key('saveApiUrlButton')));
    await tester.pumpAndSettle();

    expect(ApiService.baseUrl, 'http://192.168.1.25:8000');
    final preferences = await SharedPreferences.getInstance();
    expect(preferences.getString('api_base_url'), 'http://192.168.1.25:8000');
    await ApiService.loadSavedBaseUrl();
    expect(ApiService.baseUrl, 'http://192.168.1.25:8000');
  });
}
