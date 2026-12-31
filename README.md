# ASUS DFS Restore

Conservative recovery of 160 MHz 5 GHz operation after a DFS-triggered fallback
to 80 MHz on an ASUS GT-AXE16000 running stock ASUSWRT in access-point mode.
The tested native worker runs in router RAM without reboot hooks, NVRAM
writes or a continuously connected computer.

**Status:** experimental, hardware-specific. Native v1.5.1 is deployed and has
completed real automatic restorations. Client-side outage duration has not yet
been measured. This is not a DFS bypass: all channel clearance remains with the
router's regulatory-compliant driver.

## Why this exists

After a DFS-triggered fallback, our GT-AXE16000 in access-point mode stayed
at 80 MHz overnight in one trial. In our tests, ASUSWRT logged 160 MHz channel
candidates while the radio was still operating at 80 MHz. We suspect that
automatic DFS reentry is unreliable on the tested firmware and configuration.
See the [experiment record](docs/experiment.md#initial-problem).

ASUS DFS Restore works with stock ASUSWRT and requires no custom firmware.
It waits for safe conditions, then asks the router's own driver to restore
160 MHz.

### Related tools we consulted

- **Hindsight160**, its predecessor **`fix_160A`**, and **`sticky_160`**
  request background channel clearance for 160 MHz recovery.
  [Development thread](https://www.snbforums.com/threads/script-160mhz-channel-recovery-for-wifi-6-only-routers.96964/)
- **Squall Leonhart's Hindsight160 variant** uses the DFS cooldown to time
  recovery attempts. [Community changes](https://www.snbforums.com/threads/script-160mhz-channel-recovery-for-wifi-6-only-routers.96964/page-4)
- **ChannelHog** checks 5 GHz bandwidth daily and restarts the radio if it
  detects a drop below 160 MHz. [Source repository](https://github.com/Adamm00/ChannelHog)
- **ZW-DFS 1.0.3** is an Asuswrt-Merlin add-on that uses background CAC
  to move from a non-DFS channel onto an 80 MHz DFS channel.
  [Source repository](https://github.com/iggenio/ZW-DFS) · [Release discussion](https://www.snbforums.com/threads/release-zw-dfs-1-0-3-zero-wait-dfs-for-asuswrt-merlin-no-more-clients-stuck-on-2-4-ghz-with-smart-connect-after-a-reboot.98229/)

## Repository layout

| File | Purpose |
| --- | --- |
| `scripts/asus-dfs-restore.sh.in` | Current native recovery worker and SSH launcher |
| `scripts/asus-dfs-monitor.sh.in` | Independent read-only WSL logger |
| `scripts/asus-dfs-wifi.ps1.in` | Windows WLAN observations and change logging |
| `legacy/` | Historical WSL recovery versions, not for concurrent use |
| `configure.py` | Render exact deployment scripts using a private profile |
| `site.example.json` | Example configuration using non-production identifiers |
| `docs/` | Design, operations and evidence |

## Prerequisites

**Key-based SSH access to the router's stock ASUSWRT firmware must already
work from WSL.** Enable SSH on the router, authorize your public key for the
router account, and verify the router's SSH host key from WSL. The launcher
runs without prompts, so test access as the same WSL user who will run it.
Use the same SSH host, port, and user in `local/site.json`.

```sh
ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -p PORT USER@HOST 'echo SSH_OK'
```

## Configure locally

Run from WSL as your regular user with Python 3.9+ and OpenSSH installed.
Keep passwords and private keys outside the repository.

```sh
mkdir -p local
cp -n site.example.json local/site.json
# Edit local/site.json with the real router SSH details and BSSIDs.
python3 configure.py
python3 configure.py --check
```

Keep your existing `local/site.json` when upgrading. The templates contain
no live MAC addresses or local network credentials. Do not force-add `local/`
or raw monitoring logs. The renderer only prepares files; it never contacts
the router. Update templates in Git, then regenerate with `--force` only after
reviewing changes to local scripts.

### One or two radios

Fill in the BSSID and SSID for each radio you want to recover. The lower radio
is `eth7` (`wl0`) and the upper radio is `eth8` (`wl1`) on the tested
GT-AXE16000. For one-radio recovery, leave the other radio's BSSID and SSID
blank or omit them. At least one BSSID is required. Set `install_prefix` to a
prefix of a configured radio's SSID.

This first release intentionally preserves the tested radio mappings and
channel blocks. It is not a universal ASUS installer. The legacy dual mover
requires both radios, matching first four BSSID octets, and a shared SSID
prefix with distinct underscore-delimited suffixes. Use the native worker
for single-radio recovery.
The native worker identifies radios by interface mapping and BSSID. The
Windows scanner uses the configured radio SSIDs and supports simple ASCII
network names. If you have no extra networks to monitor, leave
`comparison_ssid`, `additional_ssid`, `additional_mlo_ssid`, and
`production_ssid` as empty strings or omit them. The scanner skips those
networks and continues to monitor the configured radios.

## Native recovery (recommended)

If the legacy WSL recovery mover is installed, **disable it before starting
the native worker**. The independent read-only logger can remain running.

```sh
~/.local/bin/asus-dfs-legacy-recover --disable   # only if installed
sh local/asus-dfs-restore.sh check
sh local/asus-dfs-restore.sh selftest
sh local/asus-dfs-restore.sh start
sh local/asus-dfs-restore.sh status
```

Use `status` to check an existing worker. When upgrading, run `selftest`,
then `stop`, then `start` and verify health. Each configured radio must be
enabled for the complete self-test.

After a router reboot, RAM-only state is lost. When Wi-Fi and SSH are ready,
run `sh local/asus-dfs-restore.sh start` again. No permanent boot hook is installed.
Use `sh local/asus-dfs-restore.sh stop` to stop new requests. A CAC already
accepted by the driver can finish.

### How the router worker restores 160 MHz

![Router worker flow. Poll the configured radios, confirm an 80 MHz fallback, wait for a safe recovery window, and request 160 MHz from the driver. Later polls verify restoration or wait before retrying.](docs/worker-flow.svg)

The worker waits at least 35 minutes on fallback. It uses a valid 160 MHz
primary from the router's automatic channel selection logs or the last
verified primary. The driver handles the channel availability check (CAC).
The worker confirms restoration only when the driver reports 160 MHz in
In-Service Monitoring (ISM).

## Independent logging

```sh
bash local/asus-dfs-monitor.sh --install
tail -10 ~/.local/state/asus-dfs-monitor/changes.csv
tail -4 ~/.local/state/asus-dfs-monitor/samples.csv
```

On Windows, run the rendered `local/asus-dfs-wifi.ps1` in Windows PowerShell:
`-SelfTest`, `-Install`, `-Status`, or `-Uninstall`. The installed task and
state live outside the repository under `%LOCALAPPDATA%\ASUSDfsWiFi`. Existing
cron jobs and scheduled tasks use installed copies, so relocating the original
downloaded files does not reinstall them. See [operations](docs/operations.md).

## Design and findings

- [Architecture and safeguards](docs/architecture.md)
- [Experiment notes and evidence](docs/experiment.md)
- [Release history](CHANGELOG.md)

## Next work

Measure packet loss, association changes and gateway/Internet reachability during
real DFS fallback and recovery. Expand configuration and test coverage without
weakening driver checks. Keep changes to the production AP out of scope.

## License

[Zero-Clause BSD (0BSD)](LICENSE)
