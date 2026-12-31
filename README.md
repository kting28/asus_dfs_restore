# ASUS DFS Restore

Conservative recovery of 160 MHz 5 GHz operation after a DFS-triggered fallback
to 80 MHz on an ASUS GT-AXE16000 running stock ASUSWRT in access-point mode.
The tested native worker runs in router RAM, without custom firmware, reboot
hooks, NVRAM writes or a continuously connected computer.

**Status:** experimental, hardware-specific. Native v1.5.1 is deployed and has
completed real automatic restorations. Client-side outage duration has not yet
been measured. This is not a DFS bypass: all channel clearance remains with the
router's regulatory-compliant driver.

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

## Configure locally

Run from WSL as your regular user. Python 3.9+, OpenSSH and a verified SSH host
key are required. Use SSH key authentication. Do not store passwords or keys
in the repository.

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

This first release intentionally preserves the tested radio mappings and
channel blocks. It is not a universal ASUS installer. The legacy dual mover
also requires both MAC addresses to share their first four octets and the
legacy SSIDs to share a prefix with distinct underscore-delimited suffixes.
The Windows scanner uses configured SSIDs and supports simple ASCII network
names. The native worker identifies radios by interface mapping and BSSID.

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
then `stop`, then `start` and verify health. Both test radios must be enabled
for the complete self-test.

After a router reboot, RAM-only state is lost. When Wi-Fi and SSH are ready,
run `sh local/asus-dfs-restore.sh start` again. No permanent boot hook is installed.
Use `sh local/asus-dfs-restore.sh stop` to stop new requests. A CAC already
accepted by the driver can finish.

### How the router worker restores 160 MHz

```mermaid
flowchart TD
    Start["Start worker on the router"] --> Poll["Poll both 5 GHz radios"]
    Poll --> Identity{"Radio enabled and interface<br/>and BSSID verified?"}
    Identity -->|No| Next["Continue polling about every 30 seconds"]
    Identity -->|Yes| Restored{"160 MHz in service?"}
    Restored -->|Yes| Remember["Record the verified primary channel"] --> Next
    Restored -->|No| Fallback{"Expected 80 MHz fallback?"}
    Fallback -->|No| Next
    Fallback -->|Yes| Ready{"Cooldown elapsed, channels clear,<br/>and no radio busy?"}
    Ready -->|Wait| Next
    Ready -->|Ready| Recheck{"Live safety checks still pass?"}
    Recheck -->|No| Next
    Recheck -->|Yes| Request["Ask the driver to restore 160 MHz"]
    Request --> Observe["Verify restoration on later polls.<br/>Apply backoff before retrying."]
    Observe --> Next
    Next --> Poll
```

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

No license has been selected yet.
