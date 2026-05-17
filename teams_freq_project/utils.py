"""Shared utility functions for Teams Frequency Analysis."""

from __future__ import annotations
import socket
from typing import Optional, Tuple
import dpkt


def parse_ip_address(addr: bytes) -> str:
    """Convert binary IP address to string representation.

    Supports both IPv4 and IPv6 addresses.

    Args:
        addr: Binary IPv4 or IPv6 address.

    Returns:
        String representation of the IP address.
    """
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            return socket.inet_ntop(family, addr)
        except (ValueError, OSError):
            continue
    return addr.hex()


def parse_transport_layer(ip_packet) -> Tuple[str, int, int]:
    """Parse transport layer protocol and ports from IP packet.

    Args:
        ip_packet: dpkt IP or IPv6 packet.

    Returns:
        Tuple of (protocol_name, source_port, dest_port).
    """
    proto = getattr(ip_packet, 'p', None)
    data = getattr(ip_packet, 'data', None)

    if proto == dpkt.ip.IP_PROTO_TCP and isinstance(data, dpkt.tcp.TCP):
        return 'TCP', data.sport, data.dport
    if proto == dpkt.ip.IP_PROTO_UDP and isinstance(data, dpkt.udp.UDP):
        return 'UDP', data.sport, data.dport

    return 'OTHER', 0, 0


def parse_transport_layer_scapy(pkt) -> Tuple[str, int, int]:
    """Parse transport layer protocol and ports from scapy packet.

    Args:
        pkt: Scapy packet object.

    Returns:
        Tuple of (protocol_name, source_port, dest_port).
    """
    from scapy.layers.inet import TCP, UDP
    from scapy.layers.inet6 import IPv6

    proto = "OTHER"
    sport = 0
    dport = 0

    if pkt.haslayer(TCP):
        proto = "TCP"
        sport = pkt.sport
        dport = pkt.dport
    elif pkt.haslayer(UDP):
        proto = "UDP"
        sport = pkt.sport
        dport = pkt.dport

    return proto, sport, dport