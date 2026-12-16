# Contributing

## Project Setup Guide
If you want to play around with the code, implement a new feature or just run the example apps, follow along with this section. If you just want to use the player in your own flutter app, you can skip this and follow the instructions in the [Getting Started Guide](README.md#getting-started-guide) section.

- Install `Node.js` and `npm` on your machine
- Run `npm ci` in the root of the cloned repository
  - This will setup [husky](https://github.com/typicode/husky) powered pre-commit git hooks
- Run `brew bundle install` in the root of the cloned repository to install needed dependencies:
  - `ktlint` for linting Kotlin code
  - `swiftlint` for linting Swift code
- Follow instructions under [Example App](#example-app) and [Integration Tests](#integration-tests) in order to have a fully working project setup, where the linter commands from the pre-commit hook succeeds

The Flutter version is pinned via FVM:
- Install [FVM](https://fvm.app/documentation/getting-started/installation)
- Run `fvm install` and `fvm use` to select the pinned version
- If you don't use FVM, ensure your Flutter version matches the pinned one in `.fvmrc`

> [!IMPORTANT]
> Use `fvm flutter ...` when running Flutter commands to ensure you are running the pinned SDK.

### For iOS Development

Clone the repository into a directory named `bitmovin_player` when building the
example locally. Flutter currently requires the checkout directory to match the
Dart package name for local SPM plugins ([upstream issue](https://github.com/flutter/flutter/issues/186881)).
The iOS CI jobs use this directory name too. For local development, use a path
dependency pointing to that checkout. Direct Git dependencies with the repository
name `bitmovin-player-flutter` are not supported with Flutter 3.44; use the published
pub.dev package for applications until the upstream fix reaches a supported stable
Flutter version.

Use the Flutter version pinned in `.fvmrc`. The iOS plugin uses Swift Package Manager
and requires iOS 15 or later. See the [migration guide](doc/ios-spm-migration.md).
The example still needs CocoaPods for Google Cast. Flutter handles both dependency
managers when building the example.

To build the example project with your own developer account, create the config file 
`example/ios/Flutter/Developer.xcconfig`. In this file, add your development team like this:

```yml
DEVELOPMENT_TEAM = YOUR_TEAM_ID
```

### Expected non-standard Podfile warning

When building the example, Flutter may print:

> All plugins found for ios are Swift Packages, but your project still has CocoaPods integration. Your project uses a non-standard Podfile and will need to be migrated to Swift Package Manager manually.

The example uses SPM for Flutter plugins and CocoaPods for Google Cast, so this
warning is expected. Keep the Podfile and CocoaPods includes in `Debug.xcconfig`
and `Release.xcconfig`; do not run `pod deintegrate` while Cast still needs it.

## Example App
To be able to use the example app, follow these steps:
1. Create a file named `.env` in the project root
1. Put your private Bitmovin Player license key inside the newly created `.env` file as `BITMOVIN_PLAYER_LICENSE_KEY=YOUR_LICENSE_KEY`, replacing `YOUR_LICENSE_KEY` with your license key which can be obtained from [Bitmovin's Dashboard](https://bitmovin.com/dashboard)
1. If you also want to enable Bitmovin Analytics, additionally add your private Bitmovin Analytics license key to the `.env` file as 
`BITMOVIN_ANALYTICS_LICENSE_KEY=YOUR_ANALYTICS_LICENSE_KEY`, replacing `YOUR_ANALYTICS_LICENSE_KEY` with your Analytics 
license key which can be obtained from [Bitmovin's Dashboard](https://bitmovin.com/dashboard)
1. In the [Dashboard](https://bitmovin.com/dashboard), add `com.bitmovin.player.flutter.example` as an allowed package name for your Player license and optionally for your Analytics license
1. Run `flutter pub get` in the project root, if not done already
1. Run `dart run build_runner build --delete-conflicting-outputs` in the project root which should generate the missing `example/lib/env/env.g.dart` file
1. Start the example app by running the command `flutter run` inside the `example/` directory
    1. If you see an error that signing for "Runner" requires a development team, follow the instructions in the section for [getting started with iOS development](#for-ios-development)

## iOS release validation

Before releasing changes to the iOS integration, build and run the example from a
clean checkout using the license setup under [Example App](#example-app). Manually
verify Player initialization, starting playback, advancing playback time, and
pausing on an iOS device or simulator.

CI builds the iOS example, checks the resolved native version, and rejects Bitmovin
pods in the example lockfile. The [playback smoke test](#playback-smoke-test) covers
start, time advance and pause on a simulator for most PRs; see the scope under
[Playback smoke test](#playback-smoke-test). Device playback and pausing still need
a manual check.

## Pull Requests

Use the current [PR template](.github/PULL_REQUEST_TEMPLATE.md) and
[PR writing guide](doc/pull-request-writing.md) for concise descriptions,
behavioral coverage summaries, and reviewer smoke tests.

Before creating a pull request, please

- Make sure all guidelines are followed
- Make sure your branch is free of merge conflicts

## Code Style and Linting

- Code needs to be free of linter errors. Linting is done via a pre-commit git hook for Dart, Kotlin and Swift code. Linter commands that are used by the pre-commit hook:
    - Dart: `flutter analyze`
    - Kotlin: `ktlint`
    - Swift: `./scripts/lint_swift.sh`
- Public API that is exported via `lib/bitmovin_player.dart` has to be documented with a description that explains _what_ it does
- Every code block that does not obviously explain itself should be commented with an explanation of _why_ and _what_ it does

## Commit message convention

While this is not enforced, feel free to follow the [conventional commits specification](https://www.conventionalcommits.org/en) for commit messages:

- `fix`: bug fixes, e.g. fix crash due to deprecated method.
- `feat`: new features, e.g. add new method to the module.
- `refactor`: code refactor, e.g. migrate from class components to hooks.
- `docs`: changes into documentation, e.g. add usage example for the module..
- `test`: adding or updating tests, e.g. add integration tests using detox.
- `chore`: tooling changes, e.g. change CI config.

## JSON

This project uses [`json_serializable`](https://pub.dev/packages/json_serializable) to deal with JSON. After creating
a new symbol that needs JSON serialization or modifying an existing one, run the following command to generate the new or updated JSON
part files:

```bash
dart run build_runner build --delete-conflicting-outputs
```

If generating the JSON part files fails consistently, try to clean the project beforehand:

```bash
flutter clean && flutter pub get
```

## Integration Tests

Integration tests are located under `example/integration_test/`. New integration tests should be added there for new 
features that get implemented.

The tests can be executed either through VSCode or by running `flutter test integration_test` in the `example/` 
directory.

Integration tests for the player SDK are written using a separate player testing framework which is located 
under `player_testing/`.

Before integration tests can be executed for the first time, a few set-up steps are needed:
1. Create a file named `.env` inside `player_testing`
1. Put your private Bitmovin Player license key inside the newly created `.env` file as `BITMOVIN_PLAYER_LICENSE_KEY=YOUR_LICENSE_KEY`, replacing `YOUR_LICENSE_KEY` with your license key which can be obtained from [Bitmovin's Dashboard](https://bitmovin.com/dashboard)
    1. If you already created an `.env` file in the project root, you can just copy it over to `player_testing`
1. Run `dart pub get` inside `player_testing`, if not done already
1. Run `dart run build_runner build` inside `player_testing` which should generate the missing `player_testing/lib/env/env.g.dart` file
1. Execute the integration tests by running `flutter test integration_test` in the `example/` directory

### Playback smoke test

`example/integration_test/playback_smoke_test.dart` loads the stable VOD fixture
`Sources.playbackSmoke` with a real license key. It passes only if the source becomes
ready, playback advances by 3 seconds, and pause takes effect, with no player error
events. Each step has a timeout, so a missing playback start fails instead of hanging.

The `Playback smoke` workflow runs it on an Android emulator and an iOS simulator
for every PR except those that only change documentation, other workflows or local
developer tooling (`scripts/playback_smoke_scope.py` has the exact skip list). It
can also be started manually. `scripts/check_playback_smoke.py`
reads the Flutter JSON report and fails unless the named test ran and passed.
The `Playback smoke result` check fails if either platform failed, was skipped or was
cancelled. It also fails when the `BITMOVIN_PLAYER_LICENSE_KEY` repository secret is
unavailable, for example on fork PRs. Dependabot PRs need the same secret name stored
as a Dependabot secret. For fork PRs, rerunning the workflow does not make the
repository secret available, so in-scope playback cannot be verified by that run.

The smoke test proves that the bumped native SDK starts licensed HLS playback on
emulated hardware. It does not cover DRM, Cast, subtitles, seeking or physical devices.

To run it locally, complete the integration test setup above, start an emulator or
simulator, and run in `example/`:

```bash
flutter test integration_test/playback_smoke_test.dart -d <device-id>
```

The key comes from `player_testing/.env`. CI writes the same file from the
repository secret and regenerates `Env` with `build_runner`, so the key never
appears in build arguments. The license must allow
`com.bitmovin.player.flutter.example`. To check the result the way CI does, add
`--file-reporter json:smoke.json` and run
`python3 ../scripts/check_playback_smoke.py smoke.json "licensed playback smoke starts, advances and pauses"`.
