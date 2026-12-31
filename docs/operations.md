# Operations and troubleshooting

## Status and evidence

```sh
sh local/asus-dfs-restore.sh status
tail -15 ~/.local/state/asus-dfs-monitor/changes.csv
tail -40 ~/.local/state/asus-dfs-monitor/events.log
```

Use the SSH target and port from your private profile when reading the router.
For a single-radio profile, use the commands for its configured interface.

```sh
ssh -p PORT USER@HOST 'date; tail -40 /tmp/asus-dfs-restore/events;
  wl -i eth7 dfs_ap_move; wl -i eth8 dfs_ap_move;
  wl -i eth7 radar_status; wl -i eth8 radar_status'
```

A recent heartbeat and verified ISM are healthy. A transient busy sample
followed by the same verified chanspec does not establish an outage. Compare
the native events with actual chanspec changes and timestamped radar syslog
records. `radar_status` can retain an older detection and pulse arrays.

## Restart, upgrade and rollback

Check status first. For an upgrade, render the reviewed source, run selftest
while all configured radios are enabled, stop the current worker, and only start the
new one after stop succeeds. Check status after one minute. The worker
resets cooldown on startup; reinstalling isn't a method to skip waiting.
Do not delete a lock for a running or unverified process. Reboot is not a
normal recovery procedure and requires explicit operator intervention.

If rolling back to a legacy WSL mover, stop native first. WSL recovery lives
in `~/.local/bin/asus-dfs-legacy-recover` and its own user cron entries. The independent
logger uses `~/.local/bin/asus-dfs-monitor`, so it can remain enabled separately.
Its installer adds two marked entries each minute, offset by 30 seconds.
To uninstall just the logger cron entries, review `crontab -l` and remove
the two entries ending in `# asus-dfs-monitor-30s` with `crontab -e`. Logs remain.

## Windows monitoring

```powershell
Get-ScheduledTask -TaskName 'asus-dfs-wifi-*'
Get-Content "$env:LOCALAPPDATA\ASUSDfsWiFi\samples.csv" -Tail 6
```

If the known task is stopped, restart it:

```powershell
Get-ScheduledTask -TaskName 'asus-dfs-wifi-*' | Start-ScheduledTask
```

The scanner uses WLAN API scan results and advertised operation information
elements, not direct radar measurements. Inspect fresh rows by BSSID and
`last_seen`. Missed/stale results, restricted Windows Location permissions,
sleep, scan caching and DFS passive scanning may create observation gaps.
Neither a missing scan nor an AP advertising 160 MHz implies the state of
any particular client connection.

## Privacy

Never commit the private local profile, logs with MAC addresses/client
identifiers, router credentials, private SSH keys, or raw syslog dumps.
Report only redacted diagnostics publicly. Research and comparison of
nearby APs are passive observations; their hardware/firmware and recovery
mechanisms are unverified.
