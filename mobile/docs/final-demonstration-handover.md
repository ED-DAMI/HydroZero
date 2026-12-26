# HydroZero Mobile — Final Demonstration Handover

Updated: 2026-12-20
Branch: feat/israe-mobile-ui
Worktree: D:\Temp\HydroZero-israe-mobile-ui

This document distinguishes code and widget-test evidence from Android runtime evidence. The Android application has not yet been installed because the local SDK platform/build tools and Gradle distribution could not be downloaded in this environment.

## What the mobile app contains

Mohamed's Flutter architecture and FastAPI contracts remain in place. The current mobile work adds:

- HydroZero branding and Clear Water theme tokens (navy, teal, aqua, coral, white), rounded cards and mobile-safe layouts.
- Bilingual English/French interface strings, a Home/Scan/History navigation bar, and API settings.
- Home wave animation, real-request-bound water-drop loader, reusable liquid-fill component and a five-wheel reading display. Motion has a reduced-motion presentation.
- Camera/gallery acquisition, manual cropping, image compression, dynamic model selection from GET /models, actual POST /predict requests and compare-all requests.
- Prediction review with leading zeroes preserved, model identity, available duration and score (clearly described as uncalibrated), confirmation/correction, local device history, history search and CSV sharing.
- Connection, malformed-response, server, unavailable-model and empty-history states.

There is no automatic full-meter detection. Cropping remains user-directed. The reading history is stored on the device; it is not server-synced. The app currently uses the model IDs returned by the backend, without inventing availability.

## Environment and verification evidence

| Check | Observed result |
| --- | --- |
| Flutter / Dart | Flutter 3.50.3 stable; Dart 3.14.3 |
| Java | JDK 21.0.2 |
| Flutter device discovery | Found Galaxy A16 (SM-A165F), Android 17/API 37, at 192.168.1.178:41081. Flutter also lists the same phone through its mDNS alias; use the explicit IP:port identifier. |
| Flutter widget/API tests | 17 passed with flutter test --no-pub |
| Flutter analyzer | No errors or warnings; 7 informational SDK deprecations. Command exits 1 because infos are reported as issues: four material.dart import notices and three TickerMode.of notices under this future Flutter SDK. |
| Flutter Doctor | Latest run recognizes Flutter/Dart and the configured Android SDK variables, detects both wireless identifiers, and passes network-resource checks. Android remains blocked because API 36 is only an incomplete directory with no android.jar. Visual Studio is absent but is not required for Android mobile builds. |
| Android SDK | platform-tools is installed (ADB 1.0.41/platform-tools 37.0.3). API 36 android.jar, Build Tools 36.0.0 and NDK 28.2.13676358 are missing. The android-36 folder is incomplete. |
| SDK package install | sdkmanager 22.0 was retried after Flutter Doctor network checks passed. It still repeatedly failed to fetch Google package manifests (IO exception) and could not resolve platforms;android-36; no packages were installed. |
| APK build | Attempted flutter build apk --debug against the explicit phone ID. Gradle 9.1.0 wrapper download did not complete; the build was stopped after no progress. No APK was produced or installed. |
| Phone UI | ADB sees the authorized phone. The latest screen capture showed its lock screen; I did not attempt to bypass the device lock. Camera/gallery permissions, app layout, animations and touch flow therefore remain unverified on-device. |

The SDK and Gradle failures are download/environment blockers, not evidence that a successful Android build occurred.

## Backend and model evidence

The existing service was available privately at 127.0.0.1:8000:

- GET /health returned status ok.
- GET /models returned crnn_ctc_56 and crnn_ctc_meilleur.
- The final CNN V4 checkpoint is not registered in the inspected API catalog. Wheel CNN and Walid's model are also not selectable in this API snapshot. The written proposal is in mobile/docs/multi-model-backend-integration-proposal.md; backend ownership was preserved.
- The ADB reverse mapping is set for the explicit device: tcp:8000 → tcp:8000. A prior phone-browser health request reached the private backend; this is connectivity evidence only, not Flutter end-to-end evidence.
- A fresh host-side multipart POST /predict using the genuine validation image train889.jpg with crnn_ctc_meilleur returned HTTP 200 and text 00029. The response contained an uncalibrated model score and an API-reported duration of approximately 3,673 ms. This was backend inference from the host, not an inference performed by the Flutter app.

For the physical phone, set the app's API address to http://127.0.0.1:8000 while ADB reverse is active. The current default http://10.0.2.2:8000 is intended for an Android emulator.

## Screenshots and recordings

No genuine screenshot of the HydroZero app or animation recording is available because no APK was built or launched. A device lock-screen diagnostic capture was deliberately not presented as an app screenshot and is not included in the repository.

## Run commands

After the SDK downloads work and the phone is manually unlocked:

~~~powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
& "$env:ANDROID_HOME\cmdline-tools\latest\bin\sdkmanager.bat" --sdk_root="$env:ANDROID_HOME" --install "platform-tools" "platforms;android-36" "build-tools;36.0.0" "ndk;28.2.13676358"

Set-Location D:\Temp\HydroZero-israe-mobile-ui\mobile
flutter doctor -v
flutter pub get
flutter test
flutter analyze
flutter build apk --debug

adb -s 192.168.1.178:41081 reverse tcp:8000 tcp:8000
flutter run -d 192.168.1.178:41081
~~~

The backend is private and should stay bound to 127.0.0.1. Start it from the mobile project root with the verified local Python environment:

~~~powershell
Set-Location D:\Temp\HydroZero-israe-mobile-ui
& D:\Documents\S5\traitement_dimage\Project_Hydro_zero\.venv-clean\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8000
~~~

If port 8000 is already occupied, check GET /health before starting another server. After the app opens, set its API address to http://127.0.0.1:8000, choose an actually listed model, select a genuine validation image, crop its digit row, and perform the request. Do not infer that a successful build or host-side API call proves this phone workflow.

## Git and preserved files

Work remains on feat/israe-mobile-ui. No push or merge was performed.

The verified Task 5 commits remain in history. The current uncommitted feature changes are scoped to mobile sources, tests, manifest, package description and this handover. The pre-existing mobile/pubspec.lock working-tree change is intentionally excluded from the commit. No SDK files, checkpoint, dataset, APK, screenshot, credential or cache is to be staged.
## APK artifact and installation

Expected APK path after a successful build:

~~~text
mobile/build/app/outputs/flutter-apk/app-debug.apk
~~~

That file does not currently exist, so there is no APK size to report. Once the SDK and Gradle downloads succeed:

~~~powershell
Set-Location D:\Temp\HydroZero-israe-mobile-ui\mobile
flutter build apk --debug
adb -s 192.168.1.178:41081 install -r .\build\app\outputs\flutter-apk\app-debug.apk
~~~

The debug APK is only the mobile client and still needs the private FastAPI service.

## Earlier local mobile commits retained

- 4f454caedd73019b56f64d26340c3f686f864b59 — dynamic multi-model API catalogs and tests.
- 53135e7265aa7c068002a952e3d6cbc39f20006f — refreshed model availability evidence.
- feb4a8b5c434fc3aac03eb093a828d6c1811861a — accurately label model-comparison failures.
- 5b8270849735afb4893f053b44f63d4ad72a7bf0 — prior demonstration handover.

The newly completed Clear Water, recognition and motion changes are committed separately after their verification. No remote branch was pushed or merged.