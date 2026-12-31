"""Offline configuration tests: no SSH, Wi-Fi, cron, or router side effects."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from configure import render, values


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads((ROOT / "site.example.json").read_text())

    def test_example_renders_all_five(self):
        rendered = render(self.profile)
        self.assertEqual(len(rendered), 5)
        self.assertTrue(all(b"@@ROUTER_" not in item for item in rendered.values()))
        self.assertIn(b"admin@192.0.2.10", rendered["asus-dfs-restore.sh"])
        self.assertIn(b"02:00:00:00:00:10", rendered["asus-dfs-restore.sh"])
        self.assertIn(b"'00:11','00:10'", rendered["asus-dfs-legacy-dual.sh"])
        self.assertIn(b'case "neighbor"', rendered["asus-dfs-wifi.ps1"])

    def test_reject_shell_injection(self):
        self.profile["router_host"] = "example; touch bad"
        with self.assertRaises(ValueError):
            render(self.profile)

    def test_duplicate_bssid_rejected(self):
        self.profile["lower_bssid"] = self.profile["upper_bssid"]
        with self.assertRaises(ValueError):
            values(self.profile)

    def test_comparison_ssid_fixture_length(self):
        self.profile["comparison_ssid"] = "ap-other"
        rendered = render(self.profile)["asus-dfs-wifi.ps1"]
        self.assertIn(b"$blob[8]=8", rendered)
        self.assertIn(b"GetBytes('ap-other')", rendered)


if __name__ == "__main__":
    unittest.main()
