# HydroZero Mobile Clear Water UI: Implementation Notes

Status: design preparation only. The Android baseline build has not yet passed
because the Android SDK licenses and required platform packages are not installed.
Do not treat this document as evidence of a runtime-verified UI.

## Existing application baseline

- Flutter/Dart application under `mobile/`; the main app and most screen state
  currently live in `lib/main.dart`.
- `MeterReviewPage` already supports model discovery, camera/gallery selection,
  image cropping and preparation, single-model prediction, compare-all,
  prediction review/correction, local reading history, CSV sharing and an API
  settings/health-check sheet.
- `lib/api_client.dart` owns `/health`, `/models` and multipart `/predict` calls.
- `lib/models.dart` stores reading text as strings, preserving leading zeros.
- `lib/app_strings.dart` contains French copy. The strings should be preserved
  during the first visual pass; bilingual support should use a centralized
  localization catalog rather than literals spread through widgets.
- Android currently identifies the app as ParkVision. The app title is
  `Lecture compteur`.

## Visual system

Use reusable theme values, with no new dependency:

| Token | Color | Intended use |
| --- | --- | --- |
| Deep Navy | `#0A2E3A` | Primary text and app bars |
| Ocean Teal | `#0D7C8F` | Primary actions and selection |
| Aqua Blue | `#75BFD3` | Secondary accents and progress |
| Soft Aqua | `#E2F1F6` | Page and supporting surfaces |
| Coral | `#E87862` | Error or correction emphasis |
| White | `#FFFFFF` | Cards and readable contrast |

Use a small spacing scale (8, 12, 16, 24, 32), 16–20 px card radii, restrained
shadows, touch targets of at least 48 px, and layouts that scroll under larger
text scaling and the keyboard. Keep motion short and optional; honor reduced
motion for any water-wave or liquid-loading effect.

## Incremental UI sequence after Android baseline passes

1. Add a shared `ThemeData` builder and palette constants. Apply it without
   changing data flow, API calls, or prediction behavior.
2. Replace ParkVision/“Lecture compteur” with HydroZero branding and the slogan
   “Every drop. Every digit.” Keep the branding model-neutral.
3. Add a simple Home / Scan / History / Settings navigation shell. Keep the
   existing scan controller/state alive while switching tabs so an in-progress
   crop, prediction, or comparison is not discarded. Keep result review inside
   Scan.
4. Move existing settings/history UI into focused widgets only where this can
   be done with small, behavior-preserving changes. Retain local storage and CSV
   sharing exactly as they work today.
5. Replace the French-only constants with an organized French/English catalog
   and a user-selectable language setting. Keep French as the initial locale.
6. Add only subtle water motion to genuine inference loading. Do not imply that
   a scan is active while the app is idle, and do not add artificial delays.

## Behavior that must remain unchanged

- Model options come from the configured backend; unavailable models remain
  unavailable rather than receiving substitute results.
- Camera and gallery inputs go through the existing crop/preparation and API
  path.
- Compare-all continues to call each model actually returned by `/models`.
- The prediction and confirmed reading remain separate string values.
- History remains local to the device and CSV export continues using saved
  actual operations.
- API address editing and connection checks remain accessible in Settings.

## Verification gate

Before UI code changes, accept Android SDK licenses and install the project
requirements (`platform-tools`, `platforms;android-36`, `build-tools;36.0.0`,
and `ndk;28.2.13676358`). Then record baseline `flutter analyze`, `flutter test`
and `flutter build apk --debug` results. A successful widget test alone is not
a substitute for the requested Android APK build.

After each UI increment, rerun analysis, tests and the debug build. Capture
runtime screenshots only from a real emulator or Android phone. Camera/gallery,
crop, backend connectivity, correction, history and CSV sharing require device
verification; browser screenshots do not establish those behaviors.

## Current blocker

Flutter 3.50.3 and bundled Dart 3.14.3 are installed under the user profile.
Android command-line tools are downloaded, but no Android platform or ADB is
available until the user accepts the SDK license prompts and installs the
packages listed above. No Android emulator or phone was detected during baseline
inspection. The baseline test run previously passed four tests; analysis
reported one informational deprecated Material import, and the APK build
stopped because Android SDK packages were missing. See the task report for the
exact setup commands and the distinction between backend smoke testing and
Flutter-to-backend end-to-end verification.

## HydroFlow motion reference and implementation notes

The supplied `Screen Recording 2026-12-20 131454.mp4` is a 4.3-second,
30-fps visual concept. Sampled frames show a centered HydroZero drop, expanding
concentric rings, a pale aqua field, and layered waves along the bottom. The
recording is treated as design reference only; it is not a runtime capture of
the current Flutter app.

After the build gate passes, implement motion with Flutter primitives and no
additional animation package:

- Draw two or three restrained, offset wave layers with `CustomPainter`; use
  one repeating controller for phase and repaint only the wave painter.
- Tie the scan loader to the existing `_isProcessing` request state. Animate a
  falling drop into expanding rings and dispose/pause its controller when the
  request ends, the route is inactive, reduced motion is requested, or the app
  is backgrounded.
- Reveal only the actual returned string with keyed digit fade/slide transitions.
  Do not create rolling placeholder values. Keep the original prediction string
  unchanged during any human correction.
- Implement liquid fill as a reusable component only for a known proportion.
  Unknown request duration remains an indeterminate loader and has no invented
  percentage.
- Respect `MediaQuery` animation preferences and app lifecycle. With reduced
  motion enabled, present a stable drop/ripple composition without continuous
  movement.

Focused verification should cover animation controller disposal, reduced-motion
rendering, request start/finish/failure transitions, unchanged five-character
prediction rendering, and genuine runtime captures on an Android device. No
motion code or runtime capture has been added yet because the baseline APK build
and device verification remain blocked.
