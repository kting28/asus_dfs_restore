# Architecture

## Hardware and regulatory scope

The target is a stock ASUS GT-AXE16000 in AP mode with a Broadcom BCA wireless
driver and `acsd2`. Tested interface mappings:

| Interface | NVRAM unit | 160 MHz block | Expected 80 MHz fallback |
| --- | --- | --- | --- |
| eth7 | wl0 | 36–64, center 50 | 36–48 |
| eth8 | wl1 | 100–128, center 114 | 149–161 |

These are the tested US channel blocks; do not assume they are available in
another regulatory domain or hardware model. The 6 GHz, 2.4 GHz and separate
production AP radios are not modified. Do not disable DFS or override channel
availability/non-occupancy restrictions.

## Native worker v1.5.1

The WSL launcher uploads a shell script through authenticated SSH and uses
`/bin/busybox sh` on the router. The bare `sh` command resolved to a hardware
memory utility on the tested firmware. The worker uses a private directory
`/tmp/asus-dfs-restore`, a single-process lock, exit cleanup, heartbeat, state
files and rotated event logs. It survives SSH disconnect but not router reboot.

1. Poll the configured radios approximately every 30 seconds, verify interface mapping
   and the configured BSSID, and ignore a disabled radio. Never use the
   displayed SSID as the native identity guard.
2. Recognize a verified 160 MHz operating state only when the driver reports
   the matching chanspec and in-service monitoring (ISM).
3. For an expected non-DFS 80 MHz fallback, require idle DFS move state
   and inspect every channel in the target block through `wl chan_info`.
4. Start a conservative 35-minute cooldown on observed fallback/new radar,
   using router monotonic uptime. Select an in-block 160 MHz primary from
   subsequent ACS timer logs or the last verified 160 MHz primary. No
   hardcoded default primary if neither exists.
5. Recheck live conditions just before dispatch. Temporarily hold if a configured
   radio is busy, and separate requests by at least 180 seconds. Ask the
   driver for `wl -i INTERFACE dfs_ap_move PRIMARY/160`, which performs CAC
   and the channel move. An accepted request is not proof of restoration.
6. Verify actual ISM on subsequent polls. Retry after at least 15 minutes,
   extended to one hour after three attempts. Reset on a new radar entry.

Only the installed production worker issues a real move. The self-test
exercises simulated requests and a separate isolated, no-move test worker
with live read-only probes. Do not launch the legacy WSL mover simultaneously.

## Operational limitations

Original recovery logic is unchanged by the repository templates. ACS
timestamps use the finite router syslog and may be lost on log rotation.
Temporary off-channel scanning can yield a busy sample even if the AP stays
at 160 MHz. A stale radar-status record is not evidence of a new event.
The driver is the final authority on CAC and non-occupancy. The script cannot
guarantee immediate restoration or uninterrupted client traffic.

Logs rotate once the current event file exceeds roughly 64 KiB, preserving
one preceding file. RAM footprint was measured at about 1.7 MB RSS and worker
CPU at about 0.2% of total router CPU capacity over one 65-second sample.
These are observations on one device, not a performance guarantee.
