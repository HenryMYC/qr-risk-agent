"""Network-policy tests that do not require a browser or internet access."""

from __future__ import annotations

import asyncio
import unittest

from sandbox_worker.network_policy import (
    BlockedNetworkTarget,
    NetworkPolicy,
    parse_ports,
)


class NetworkPolicyTests(unittest.TestCase):
    def test_private_ip_is_blocked(self) -> None:
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(NetworkPolicy().validate("http://127.0.0.1/"))

    def test_metadata_ip_is_blocked(self) -> None:
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(
                NetworkPolicy().validate(
                    "http://169.254.169.254/latest/meta-data/"
                )
            )

    def test_non_http_scheme_is_blocked(self) -> None:
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(NetworkPolicy().validate("file:///etc/passwd"))

    def test_multicast_ip_is_blocked(self) -> None:
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(NetworkPolicy().validate("http://224.0.0.1/"))

    def test_disallowed_port_is_blocked(self) -> None:
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(NetworkPolicy().validate("https://example.com:8443/"))

    def test_explicit_fixture_host_requires_an_allowed_port(self) -> None:
        policy = NetworkPolicy(
            allowed_hosts=frozenset({"fixture.local"}),
            allowed_ports=frozenset({8080}),
        )
        host, addresses = asyncio.run(
            policy.validate("http://fixture.local:8080/login")
        )
        self.assertEqual(host, "fixture.local")
        self.assertEqual(addresses, ("fixture.local",))
        with self.assertRaises(BlockedNetworkTarget):
            asyncio.run(policy.validate("http://fixture.local:9000/login"))

    def test_invalid_configured_port_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_ports("0,443")


if __name__ == "__main__":
    unittest.main()
