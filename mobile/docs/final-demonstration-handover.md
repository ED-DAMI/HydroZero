# HydroZero Mobile: Final Demonstration Handover

Verification date: 2026-12-20

Branch: `feat/israe-mobile-ui`

This handover records the current mobile worktree and the checks actually run.
It does not treat a successful Dart test run as Android or phone verification.

## What is present

The inherited Flutter app remains a single scrollable recognition page. It has
camera and gallery selection, a crop step, compressed JPEG upload, model
selection from `GET /models`, a real `POST /predict` client, prediction review
and correction, device-local history, CSV sharing, API address settings and a
compare-all flow. These existing paths were preserved.

The recent mobile changes make model catalogs dynamic, preserve backend model
IDs, allow optional response scores and durations, report unavailable models,
and show partial model-comparison outcomes without inventing a result. Model
scores are explicitly labelled as uncalibrated when present.

This checkout is not yet the full Clear Water / HydroFlow redesign: the app
title is still “Lecture compteur”, the README still says ParkVision, the UI is
French-only, and the application remains a single page. No custom wave, droplet,
liquid-fill or digit-reveal animation was found in the Flutter implementation.
These are visible limitations, not features verified by this handover.

## Environment and automated checks

| Check | Result |
| --- | --- |
| Flutter | 3.50.3 stable |
| Dart | 3.14.3 |
| `flutter analyze` | Exit 1 from one informational deprecation at `lib/main.dart:4`; no errors or warnings reported |
| `flutter analyze --no-fatal-infos` | Exit 0; the same deprecation remains |
| `flutter test` | 13 passed |
| Android devices / emulators | No Android device; no emulator sources found. Windows and Chrome are the only detected targets. |
| Android SDK / ADB | The configured SDK directory has command-line tools only; `platform-tools/adb.exe` is absent. |
| `flutter build apk --debug` | Blocked: Flutter reports “No Android SDK found.” No APK was generated. |
| Python | Verified environment reports Python 3.11.9 |
| `uv pip check` | Passed: 181 packages checked, all compatible |
| Backend `pytest -q` | 250 passed, 1 failed in 219.45s. The existing `test_recorded_homepage_sample_is_in_validation_split` found the split row but failed because its referenced `train889.jpg` is absent from this worktree. No test or dataset was changed. |

The clean Python environment does not contain the `pip` module, so
`python -m pip check` was unavailable. `uv pip check` provided the equivalent
dependency consistency check and passed.

The Flutter analyzer currently reports this informational SDK deprecation:
`package:flutter/material.dart` at `lib/main.dart:4` is deprecated by the
installed Flutter 3.50.3 SDK. It was not changed as part of final verification.

## Model availability

An earlier local `TestClient` API catalog check exposed only these selectable
models:

- `crnn_ctc_56`
- `crnn_ctc_meilleur`

The Flutter client uses those IDs from the API response rather than hardcoding
availability. A device-to-backend HTTP inference was **not** verified in this
run.

The final CNN Multi-head ResNet18 V4 checkpoint and configuration exist in the
repository, but the inspected backend catalog does not register that checkpoint.
The Wheel CNN is not registered with a verified config/reader contract, and
Walid's inspected ViT variants do not have matching checkpoints in the checked
repository snapshot. They must not be presented as available by the mobile app
until their owners and the backend owner complete and verify registration. See
[`multi-model-backend-integration-proposal.md`](multi-model-backend-integration-proposal.md).

## Launching the application

From a checkout with the locked project environment installed, start the
backend in a private development network:

```powershell
uv sync --locked
uv run uvicorn app.api:app --host 0.0.0.0 --port 8000
```

Do not port-forward this development service to the public internet. Keep the
laptop firewall restricted to the private network used for the demo.

In another PowerShell window:

```powershell
Set-Location mobile
flutter pub get
flutter run
```

The default API address `http://10.0.2.2:8000` is for an Android emulator. On a
physical phone, open Settings in the app and enter the laptop's private LAN
address, for example `http://192.168.1.10:8000`. The phone and laptop must be on
the same trusted Wi-Fi network and the backend must listen on an interface the
phone can reach. `localhost` on the phone refers to the phone itself.

For USB debugging, enable Developer options and USB debugging on the phone,
connect it by USB, accept the computer authorization prompt on the phone, then
check `adb devices` and run `flutter devices` before `flutter run`. This setup
could not be completed or tested here because ADB and an Android device are
unavailable.

## APK status and installation

No debug APK exists yet. Expected output after installing a valid Android SDK
and successfully rebuilding is:

```text
mobile/build/app/outputs/flutter-apk/app-debug.apk
```

Build and install after ADB/device setup with:

```powershell
Set-Location mobile
flutter build apk --debug
adb install -r .\build\app\outputs\flutter-apk\app-debug.apk
```

The APK is only a client. Recognition still requires the FastAPI backend to be
running and reachable from the phone. No signing credentials or release build
were created.

## Screenshots, recordings, and runtime checks

No genuine Android screenshots or recordings were captured. There was no
Android device or emulator to launch the app on, and the APK build was blocked
by the missing Android SDK components. Consequently, camera/gallery
permissions, cropping on-device, touch layout, keyboard behavior, language
switching, animations, reduced-motion behavior, live inference, confirmation,
history sharing, and network interruption were not end-to-end verified here.
Compilation and widget tests are not substitutes for those checks.

## Local commits and worktree protection

Task 5 changes already committed locally:

- `4f454caedd73019b56f64d26340c3f686f864b59` — dynamic multi-model API catalogs and tests.
- `53135e7265aa7c068002a952e3d6cbc39f20006f` — refreshed model availability evidence.
- `feb4a8b5c434fc3aac03eb093a828d6c1811861a` — accurately label model-comparison failures.

Earlier local mobile design/motion notes:

- `9ead2d19741c46f3fae5b498cb9adf2072474cf2` — Clear Water UI implementation notes.
- `ebe71717a2eb72581daa42bdc5b748acc25dff48` — HydroFlow motion design notes.

This handover is committed separately from feature and environment files. No SDK,
cache, APK, screenshot, credential, dataset, or checkpoint is included. The
pre-existing unstaged `mobile/pubspec.lock` change was deliberately left out.

## Final status

- **Implemented and automated-tested:** dynamic API-driven model catalog,
  prediction request handling, optional fields, error reporting, comparison
  behavior, serialization/history compatibility and model disagreement helper.
- **Verified in this run:** Flutter tests, Python dependency consistency, and
  the full Python suite result (including its missing-image failure).
- **Blocked:** Android APK build and all physical/emulator end-to-end and visual
  checks, pending a complete Android SDK and an Android device or AVD.
- **Pending team integration:** backend registration for the final V4 CNN,
  verified Wheel CNN registration, and Walid's selected ViT checkpoint and
  inference contract.

The immediate next demonstration prerequisite is to install Android SDK
platform-tools, an Android platform/build-tools version supported by the
Flutter Gradle project, and an emulator image or connect a physical Android
phone. Then rerun `flutter doctor -v`, build the APK, and perform the listed
device workflows against the private laptop backend.
