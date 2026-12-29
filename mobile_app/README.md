# Support Ticket Routing - Mobile App

Flutter app that submits new support tickets to the FastAPI service and
shows the routing result together with the ticket history. The ticket form
lets you pick between Logistic Regression and Random Forest. To make both
models available, run the ML training step from the root README before
starting the app.

## Run

```bash
flutter pub get
flutter run
```

The default API address is `http://192.168.1.109:8000` (this machine's Wi-Fi
IP). You can change and save it from the **Settings** screen. The phone and
the computer must be on the same Wi-Fi network. On the Android emulator,
enter `http://10.0.2.2:8000` in Settings if needed.

You can also set the default address at build time:

```bash
flutter run --dart-define=API_URL=http://COMPUTER_IP:8000
```

Run tests with `flutter test` and static analysis with `flutter analyze`.
