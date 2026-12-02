import 'package:bitmovin_player/bitmovin_player.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:player_testing/env/env.dart';
import 'package:player_testing/player_testing.dart';

/// CI writes the license key into `player_testing/.env` before building, so
/// the generated `Env` provides it. A local `--dart-define` still overrides it.
const _definedLicenseKey = String.fromEnvironment(
  'BITMOVIN_PLAYER_LICENSE_KEY',
);

/// The name the `Playback smoke` workflow requires to pass in the test report.
const smokeTestName = 'licensed playback smoke starts, advances and pauses';

const _readyTimeout = Duration(seconds: 60);
const _playbackTimeout = Duration(seconds: 60);
const _pauseTimeout = Duration(seconds: 20);
const _requiredPlayedSeconds = 3.0;

String _licenseKey() {
  if (_definedLicenseKey.isNotEmpty) {
    return _definedLicenseKey;
  }
  return Env.bitmovinPlayerLicenseKey;
}

/// Awaits [future] and fails with [step] and any player errors on timeout.
Future<T> _within<T>(Future<T> future, Duration timeout, String step) {
  return future.timeout(
    timeout,
    onTimeout: () {
      final errors = receivedErrors()
          .map(
            (error) => '${error.runtimeType}(${error.code}): '
                '${error.message}',
          )
          .join('; ');
      fail(
        'Playback smoke: $step did not happen within ${timeout.inSeconds}s. '
        'Player errors: ${errors.isEmpty ? 'none' : errors}',
      );
    },
  );
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets(
    smokeTestName,
    (_) async {
      final licenseKey = _licenseKey();
      expect(
        licenseKey,
        isNot(anyOf(isEmpty, equals('_UNUSED_'))),
        reason: 'A real Bitmovin Player license key is required. '
            'See CONTRIBUTING.md#playback-smoke-test.',
      );

      await startPlayerTest(
        () async {
          await _within(
            loadSourceConfig(Sources.playbackSmoke),
            _readyTimeout,
            'source ready',
          );

          final reached = await _within(
            playFor(_requiredPlayedSeconds),
            _playbackTimeout,
            'playback advancing by ${_requiredPlayedSeconds}s',
          );
          expect(reached.time, greaterThanOrEqualTo(_requiredPlayedSeconds));

          await verifyPlayer((player) async {
            expect(await player.isPlaying, isTrue);
          });

          await _within(
            callPlayerAndExpectEvent((player) => player.pause(), P(E.paused)),
            _pauseTimeout,
            'pause',
          );
          await verifyPlayer((player) async {
            expect(await player.isPlaying, isFalse);
          });

          expect(receivedErrors(), isEmpty);
        },
        playerConfig: PlayerConfig(key: licenseKey),
      );
    },
    timeout: const Timeout(Duration(minutes: 3)),
  );
}
