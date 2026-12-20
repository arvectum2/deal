"""CLI rejects unsafe hosts before any network fetch."""

import json
import subprocess
import sys

from arvectum_data.connectors import DiscoveredResource, DiscoveryPage

from dealforge import cli
from dealforge.adapters import data_platform as platform


def test_cli_rejects_private_address() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "dealforge.cli",
            "discover-url",
            "http://127.0.0.1:9000/private",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    assert "Rejected unsafe URL" in completed.stderr
    assert "127.0.0.1" not in completed.stdout


def test_discover_cli_serializes_only_an_unverified_source_candidate(monkeypatch, capsys) -> None:
    url = "https://fixture.invalid/source"
    calls = []

    class SyntheticDiscoverer:
        name = "dealforge_fixture"

        def discover(self, query, *, cursor=None, limit=10):
            calls.append((query, cursor, limit))
            return DiscoveryPage(resources=(DiscoveredResource(
                canonical_uri=query,
                provider=self.name,
                source_type="url",
                title="Synthetic source only",
                rank=1,
            ),))

    def no_default_connector():
        raise AssertionError("fixture must not instantiate the actual connector")

    monkeypatch.setattr(platform, "ManualURLConnector", no_default_connector)
    adapter = platform.DataPlatformDiscovery(SyntheticDiscoverer())
    monkeypatch.setattr(cli, "DataPlatformDiscovery", lambda: adapter)
    monkeypatch.setattr(sys, "argv", ["dealforge", "discover-url", url])

    assert cli.main() == 0
    assert calls == [(url, None, 1)]
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out) == [{
        "url": url,
        "source": "dealforge_fixture",
        "source_type": "url",
        "title": "Synthetic source only",
        "rank": 1,
    }]
