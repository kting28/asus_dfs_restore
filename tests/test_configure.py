"""Offline configuration tests: no SSH, Wi-Fi, cron, or router side effects."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from configure import OPTIONAL_MONITOR_SSIDS, render, values


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads((ROOT / "site.example.json").read_text())

    def test_example_renders_current_scripts(self):
        rendered = render(self.profile)
        self.assertEqual(set(rendered), {
            "asus-dfs-restore.sh", "asus-dfs-monitor.sh", "asus-dfs-wifi.ps1",
        })
        self.assertTrue(all(b"@@ROUTER_" not in item for item in rendered.values()))
        self.assertIn(b"admin@192.0.2.10", rendered["asus-dfs-restore.sh"])
        self.assertIn(b"02:00:00:00:00:10", rendered["asus-dfs-restore.sh"])
        self.assertIn(b'{ "test_5G-1", "test_5G-2" };', rendered["asus-dfs-wifi.ps1"])

    def test_reject_shell_injection(self):
        self.profile["router_host"] = "example; touch bad"
        with self.assertRaises(ValueError):
            render(self.profile)

    def test_duplicate_bssid_rejected(self):
        self.profile["lower_bssid"] = self.profile["upper_bssid"]
        with self.assertRaises(ValueError):
            values(self.profile)

    def test_two_radios_can_use_different_bssid_prefixes_and_ssids(self):
        self.profile["upper_bssid"] = "06:00:00:00:00:11"
        self.profile["upper_ssid"] = "upstairs"
        rendered = render(self.profile)
        self.assertIn(b"06:00:00:00:00:11", rendered["asus-dfs-restore.sh"])
        self.assertIn(b'{ "test_5G-1", "upstairs" };', rendered["asus-dfs-wifi.ps1"])

    def test_single_radio_profiles(self):
        for band, disabled, interface in (
            ("lower", "upper", "eth7"),
            ("upper", "lower", "eth8"),
        ):
            with self.subTest(band=band):
                profile = dict(self.profile)
                profile[f"{band}_ssid"] = "test"
                profile[f"{disabled}_bssid"] = ""
                del profile[f"{disabled}_ssid"]
                rendered = render(profile)
                self.assertIn(f"radios='{interface}'".encode(), rendered["asus-dfs-restore.sh"])
                self.assertIn(f"for radio in {interface};".encode(), rendered["asus-dfs-monitor.sh"])
                self.assertIn(b'{ "test" };', rendered["asus-dfs-wifi.ps1"])
                self.assertIn(b"GetBytes('test')", rendered["asus-dfs-wifi.ps1"])

    def test_no_radios_rejected(self):
        self.profile["lower_bssid"] = ""
        del self.profile["upper_bssid"]
        with self.assertRaisesRegex(ValueError, "at least one radio"):
            values(self.profile)

    def test_optional_monitor_ssids_can_be_omitted(self):
        for key in OPTIONAL_MONITOR_SSIDS:
            del self.profile[key]
        rendered = render(self.profile)["asus-dfs-wifi.ps1"]
        self.assertIn(b'{ "test_5G-1", "test_5G-2" };', rendered)

    def test_configured_monitor_ssid_is_included(self):
        self.profile["comparison_ssid"] = "ap-other"
        rendered = render(self.profile)["asus-dfs-wifi.ps1"]
        self.assertIn(b'{ "test_5G-1", "test_5G-2", "ap-other" };', rendered)

    def test_invalid_monitor_ssid_is_rejected(self):
        self.profile["comparison_ssid"] = 'bad"name'
        with self.assertRaises(ValueError):
            render(self.profile)


if __name__ == "__main__":
    unittest.main()
