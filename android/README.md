# Android host project

- Application ID / namespace: `com.withmate.app`
- Minimum Android API: 23
- Java toolchain: 17
- Gradle wrapper: 8.12
- Android Gradle Plugin: 8.10.1
- Kotlin Gradle Plugin: 2.1.0

## Local build

1. Install Android Studio / Android SDK and JDK 17.
2. Run `flutter pub get` from the repository root.
3. Run `flutter build apk --debug`.

Flutter writes the machine-specific `android/local.properties` file automatically. Do not commit it.

## Permissions

Location is declared for user-initiated foreground use. Background location and foreground-service location permissions are intentionally not declared until their user-facing disclosure and runtime behavior are implemented and tested.

The exact-alarm permission is declared for the scheduled morning weather reminder. Android may still require the user to grant special access; scheduling code must handle denial and inexact fallback.

## Signing

No production keystore or signing credentials are stored in this repository. A release APK must not be distributed until a private upload keystore is configured outside Git and the release build is verified.
