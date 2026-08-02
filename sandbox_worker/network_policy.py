"""SSRF-resistant URL policy for browser navigation and subrequests."""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from typing import Iterable, Tuple
from urllib.parse import urlsplit


class BlockedNetworkTarget(ValueError):
    """Raised when a browser request violates the worker network policy."""


@dataclass(frozen=True)
class NetworkPolicy:
    allowed_hosts: frozenset[str] = frozenset()
    allowed_ports: frozenset[int] = frozenset({80, 443})

    async def validate(self, url: str) -> Tuple[str, Tuple[str, ...]]:
        parsed = urlsplit(url)
        if parsed.scheme.lower() not in {"http", "https"}:
            raise BlockedNetworkTarget("Only HTTP and HTTPS are allowed")
        if parsed.username is not None or parsed.password is not None:
            raise BlockedNetworkTarget("Embedded credentials are not allowed")
        hostname = (parsed.hostname or "").rstrip(".").lower()
        if not hostname:
            raise BlockedNetworkTarget("Hostname is required")
        try:
            port = parsed.port
        except ValueError as exc:
            raise BlockedNetworkTarget("Invalid port") from exc
        effective_port = port or (443 if parsed.scheme.lower() == "https" else 80)
        if effective_port not in self.allowed_ports:
            raise BlockedNetworkTarget("Port is not allowed")

        # Explicit hosts are only for controlled fixtures. They bypass public-IP
        # resolution, but never bypass the configured port allow-list.
        if hostname in self.allowed_hosts:
            return hostname, (hostname,)

        try:
            addresses = await asyncio.to_thread(
                self._resolve, hostname, effective_port
            )
        except (OSError, UnicodeError) as exc:
            raise BlockedNetworkTarget("Hostname resolution failed") from exc
        if not addresses:
            raise BlockedNetworkTarget("Hostname did not resolve")
        for address in addresses:
            try:
                ip = ipaddress.ip_address(address)
            except ValueError as exc:
                raise BlockedNetworkTarget("Hostname returned an invalid address") from exc
            if not ip.is_global or ip.is_multicast or ip.is_unspecified:
                raise BlockedNetworkTarget(
                    "Private, loopback, link-local, reserved and non-global targets are blocked"
                )
        return hostname, addresses

    @staticmethod
    def _resolve(hostname: str, port: int) -> Tuple[str, ...]:
        values = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        return tuple(sorted({item[4][0] for item in values}))


def parse_csv_set(value: str) -> frozenset[str]:
    return frozenset(
        item.strip().rstrip(".").lower()
        for item in value.split(",")
        if item.strip()
    )


def parse_ports(
    value: str, default: Iterable[int] = (80, 443)
) -> frozenset[int]:
    if not value.strip():
        return frozenset(default)
    ports = frozenset(int(item.strip()) for item in value.split(",") if item.strip())
    if not ports or any(port < 1 or port > 65535 for port in ports):
        raise ValueError("SANDBOX_ALLOWED_PORTS must contain valid TCP ports")
    return ports
