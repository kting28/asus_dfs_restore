# Changelog

## Unreleased

- Support native DFS recovery for one or two configured 5 GHz radios.

## Native v1.5.1 — initial repository import

- Preserve the December 28 deployed worker logic and all five original scripts.
- Track deployment templates with an ignored site-specific profile.
- Add a renderer and architecture, operations and experiment documentation.
- Native identity is based on BSSID and interface mapping, independent of SSID.
- Suppress a benign disappearing-process diagnostic during worker shutdown.
- Confirmed Dec 30 automatic upper-radio recovery on the first request.

## Earlier history

- Native v1.4: RAM-only two-radio worker, driver-managed background CAC,
  cooldown, staggered dispatch, log rotation and on-router self-test.
- Dual WSL mover: monitored both test radios and automatically restored them.
- Initial WSL mover: upper radio only; dispatch guard fixed after live testing.
- Independent WSL and Windows observation tools established channel-width and
  recovery timelines.
