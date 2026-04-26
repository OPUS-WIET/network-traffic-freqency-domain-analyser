"""PCAP reading and flow grouping utilities."""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Iterable, List, Tuple
import dpkt
import socket

PacketTuple = Tuple[float, int, str, int, str, int, str]
"""Tuple of (timestamp_sec, length, src_ip, src_port, dst_ip, dst_port, protocol)."""


def _inet_to_str(addr: bytes) -> str:
    """Convert binary IP address to string representation.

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


def _parse_transport(ip):
    """Parse transport layer protocol and ports from IP packet.

    Args:
        ip: dpkt IP or IPv6 packet.

    Returns:
        Tuple of (protocol_name, source_port, dest_port).
    """
    proto = getattr(ip, 'p', None)
    data = getattr(ip, 'data', None)
    if proto == dpkt.ip.IP_PROTO_TCP and isinstance(data, dpkt.tcp.TCP):
        return 'TCP', data.sport, data.dport
    if proto == dpkt.ip.IP_PROTO_UDP and isinstance(data, dpkt.udp.UDP):
        return 'UDP', data.sport, data.dport
    return 'OTHER', 0, 0


def iter_packets(pcap_path: Path, start_sec: float = 0, end_sec: float = 0) -> Iterable[PacketTuple]:
    """Iterate over packets in a pcap file.

    Args:
        pcap_path: Path to pcap or pcapng file.
        start_sec: Skip packets before this timestamp (relative to first packet).
        end_sec: Stop at this timestamp (0 = process all packets).

    Yields:
        PacketTuple: (timestamp_sec, length, src_ip, src_port, dst_ip, dst_port, protocol).
    """
    if end_sec > 0 and start_sec >= end_sec:
        raise ValueError(f"start_sec ({start_sec}) must be less than end_sec ({end_sec})")
    with pcap_path.open('rb') as fh:
        header = fh.read(4)
        fh.seek(0)
        reader = dpkt.pcapng.Reader(fh) if header == b'\x0a\x0d\x0d\x0a' else dpkt.pcap.Reader(fh)
        first_ts = None
        for ts, buf in reader:
            ts_raw = float(ts)
            if first_ts is None:
                first_ts = ts_raw
            ts_sec = ts_raw - first_ts
            if start_sec > 0 and ts_sec < start_sec:
                continue
            if end_sec > 0 and ts_sec >= end_sec:
                break
            try:
                eth = dpkt.ethernet.Ethernet(buf)
                net = eth.data
                if isinstance(net, dpkt.ip.IP):
                    src = _inet_to_str(net.src)
                    dst = _inet_to_str(net.dst)
                    proto_name, sport, dport = _parse_transport(net)
                elif isinstance(net, dpkt.ip6.IP6):
                    src = _inet_to_str(net.src)
                    dst = _inet_to_str(net.dst)
                    nxt = getattr(net, 'nxt', None)
                    if nxt == dpkt.ip.IP_PROTO_TCP and isinstance(net.data, dpkt.tcp.TCP):
                        proto_name, sport, dport = 'TCP', net.data.sport, net.data.dport
                    elif nxt == dpkt.ip.IP_PROTO_UDP and isinstance(net.data, dpkt.udp.UDP):
                        proto_name, sport, dport = 'UDP', net.data.sport, net.data.dport
                    else:
                        proto_name, sport, dport = 'OTHER', 0, 0
                else:
                    continue
                yield ts_sec, int(len(buf)), src, int(sport), dst, int(dport), proto_name
            except Exception:
                continue


def read_packets(pcap_path: Path, start_sec: float = 0, end_sec: float = 0) -> List[PacketTuple]:
    """Read all packets from a pcap file into a list.

    Args:
        pcap_path: Path to pcap or pcapng file.
        start_sec: Skip packets before this timestamp.
        end_sec: Stop at this timestamp.

    Returns:
        List of PacketTuple objects.
    """
    return list(iter_packets(pcap_path, start_sec, end_sec))


def canonical_flow_key(src: str, sport: int, dst: str, dport: int, proto: str) -> Tuple[str, int, str, int, str]:
    """Create canonical (direction-independent) flow key.

    Ensures bidirectional flows between the same endpoints map to the same key.

    Args:
        src: Source IP address.
        sport: Source port.
        dst: Destination IP address.
        dport: Destination port.
        proto: Protocol name ("TCP", "UDP", etc).

    Returns:
        Canonical 5-tuple with sorted addresses.
    """
    a = (src, sport)
    b = (dst, dport)
    return (a[0], a[1], b[0], b[1], proto) if a <= b else (b[0], b[1], a[0], a[1], proto)


def direction_sign(src: str, sport: int, flow_key: Tuple[str, int, str, int, str]) -> int:
    """Determine direction sign for packet length encoding.

    Returns +1 if packet is in forward direction, -1 if reverse.

    Args:
        src: Source IP address from packet.
        sport: Source port from packet.
        flow_key: Canonical flow key.

    Returns:
        1 for forward direction, -1 for reverse.
    """
    return 1 if (src, sport) == (flow_key[0], flow_key[1]) else -1


def group_flows(packet_rows: List[PacketTuple]) -> Dict[Tuple[str, int, str, int, str], List[PacketTuple]]:
    """Group packets into bidirectional flows.

    Args:
        packet_rows: List of PacketTuple objects.

    Returns:
        Dictionary mapping canonical flow key to list of packets.
    """
    flows: Dict[Tuple[str, int, str, int, str], List[PacketTuple]] = {}
    for row in packet_rows:
        ts, length, src, sport, dst, dport, proto = row
        key = canonical_flow_key(src, sport, dst, dport, proto)
        flows.setdefault(key, []).append(row)
    return flows