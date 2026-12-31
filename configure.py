#!/usr/bin/env python3
"""Render deployment scripts from an ignored local/site.json. Never deploy."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = (
    "scripts/asus-dfs-restore.sh.in",
    "scripts/asus-dfs-monitor.sh.in",
    "scripts/asus-dfs-wifi.ps1.in",
    "legacy/asus-dfs-legacy-dual.sh.in",
    "legacy/asus-dfs-legacy-recover.sh.in",
)
TOKEN = re.compile(r"@@([A-Z_]+)@@")
SSID_PATTERN = r"[A-Za-z0-9_.-]{1,32}"
OPTIONAL_MONITOR_SSIDS = (
    "comparison_ssid",
    "additional_ssid",
    "additional_mlo_ssid",
    "production_ssid",
)


def values(profile):
    p = dict(profile)
    for key, pattern in {
        "router_host": r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}",
        "router_user": r"[A-Za-z_][A-Za-z0-9_.-]{0,63}",
        "lower_bssid": r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}",
        "upper_bssid": r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}",
        "lower_ssid": SSID_PATTERN,
        "upper_ssid": SSID_PATTERN,
        "install_prefix": SSID_PATTERN,
    }.items():
        if not isinstance(p.get(key), str) or not re.fullmatch(pattern, p[key]):
            raise ValueError("Invalid or missing profile setting: " + key)
    for key in OPTIONAL_MONITOR_SSIDS:
        ssid = p.setdefault(key, "")
        if not isinstance(ssid, str) or (ssid and not re.fullmatch(SSID_PATTERN, ssid)):
            raise ValueError("Invalid profile setting: " + key)
    port = p.get("router_port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Invalid router_port")
    for key in ("lower_bssid", "upper_bssid"):
        p[key] = p[key].upper()
    if p["lower_bssid"] == p["upper_bssid"]:
        raise ValueError("Radio BSSIDs must be different")
    # Preserve the legacy dual script's original suffix substitution logic.
    if p["lower_bssid"][:12] != p["upper_bssid"][:12]:
        raise ValueError("Legacy mover requires matching first four BSSID octets")
    low = p["lower_ssid"].rsplit("_", 1)
    high = p["upper_ssid"].rsplit("_", 1)
    if len(low) != 2 or len(high) != 2 or low[0] != high[0] or low[1] == high[1]:
        raise ValueError("Legacy mover requires SSIDs with shared prefix and distinct _suffixes")
    if not any(p[k].lower().startswith(p["install_prefix"].lower())
               for k in ("lower_ssid", "upper_ssid")):
        raise ValueError("Windows installer prefix must match a monitored SSID")
    result = {key.upper(): str(value) for key, value in p.items()}
    monitored_keys = ("lower_ssid", "upper_ssid", *OPTIONAL_MONITOR_SSIDS)
    result.update(
        LOWER_SUFFIX=p["lower_bssid"][-5:],
        UPPER_SUFFIX=p["upper_bssid"][-5:],
        LOWER_SSID_SUFFIX=low[1],
        UPPER_SSID_SUFFIX=high[1],
        MONITORED_SSIDS=", ".join(f'"{p[key]}"' for key in monitored_keys if p[key]),
    )
    return result


def render(profile):
    mapping = values(profile)
    result = {}
    for rel in FILES:
        source = ROOT / rel
        content = source.read_bytes().decode("utf-8")
        rendered = TOKEN.sub(lambda m: mapping[m.group(1)], content)
        if TOKEN.search(rendered):
            raise ValueError("Unresolved token in " + rel)
        result[source.name.removesuffix(".in")] = rendered.encode("utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare existing local scripts without modifying them")
    parser.add_argument("--force", action="store_true",
                        help="replace differing generated scripts after review")
    args = parser.parse_args()
    if args.check and args.force:
        parser.error("choose --check or --force")
    local = ROOT / "local"
    try:
        profile = json.loads((local / "site.json").read_text(encoding="utf-8"))
        scripts = render(profile)
        differences = [name for name, data in scripts.items()
                       if not (local / name).is_file()
                       or (local / name).read_bytes() != data]
        if args.check:
            if differences:
                parser.exit(1, "Missing or different: " + ", ".join(differences) + "\n")
            print("All five generated scripts match.")
            return
        if not args.force:
            changed = [name for name in differences if (local / name).exists()]
            if changed:
                parser.exit(1, "Existing scripts differ; review before --force: "
                            + ", ".join(changed) + "\n")
        for name, data in scripts.items():
            path = local / name
            if name in differences:
                path.write_bytes(data)
            if name.endswith(".sh"):
                path.chmod(0o700)
        print("Deployment scripts ready in local/. Nothing deployed.")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Configuration failed: {exc}\n")


if __name__ == "__main__":
    main()
