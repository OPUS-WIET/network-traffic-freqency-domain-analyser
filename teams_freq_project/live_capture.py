"""Live network capture utilities using scapy."""

from __future__ import annotations
import socket
import threading
import time
from pathlib import Path
from typing import Iterable, List, Tuple, Optional, Dict
from collections import OrderedDict
from scapy.all import AsyncSniffer, Packet, IP, TCP, UDP
from scapy.layers.inet6 import IPv6

PacketTuple = Tuple[float, int, str, int, str, int, str]
"""Tuple of (timestamp_sec, length, src_ip, src_port, dst_ip, dst_port, protocol)."""

FlowKey = Tuple[str, int, str, int, str]
"""Tuple of (src_ip, src_port, dst_ip, dst_port, protocol)."""


def format_flow_name(flow_key: FlowKey) -> str:
    """Format flow key into directory-friendly name.

    Args:
        flow_key: Tuple of (src_ip, src_port, dst_ip, dst_port, protocol).

    Returns:
        String in format: srcip_srcport_dstip_dstport_prot
    """
    src_ip, src_port, dst_ip, dst_port, proto = flow_key
    return f"{src_ip}_{src_port}_{dst_ip}_{dst_port}_{proto}"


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


def _parse_scapy_packet(pkt: Packet) -> Optional[PacketTuple]:
    """Parse scapy packet into PacketTuple.

    Args:
        pkt: Scapy packet object.

    Returns:
        PacketTuple or None if parsing fails.
    """
    try:
        if not pkt.haslayer(IP) and not pkt.haslayer(IPv6):
            return None

        if pkt.haslayer(IP):
            net = pkt[IP]
            src = str(net.src)
            dst = str(net.dst)
            proto = "TCP" if pkt.haslayer(TCP) else "UDP" if pkt.haslayer(UDP) else "OTHER"
            sport = pkt.sport if pkt.haslayer(TCP) or pkt.haslayer(UDP) else 0
            dport = pkt.dport if pkt.haslayer(TCP) or pkt.haslayer(UDP) else 0
        else:
            net = pkt[IPv6]
            src = str(net.src)
            dst = str(net.dst)
            proto = "TCP" if pkt.haslayer(TCP) else "UDP" if pkt.haslayer(UDP) else "OTHER"
            sport = pkt.sport if pkt.haslayer(TCP) or pkt.haslayer(UDP) else 0
            dport = pkt.dport if pkt.haslayer(TCP) or pkt.haslayer(UDP) else 0

        ts = float(pkt.time)
        length = int(len(pkt))
        return ts, length, src, int(sport), dst, int(dport), proto
    except Exception as e:
        return None


class LiveCapture:
    """Live packet capture and analysis.

    Captures packets from a network interface using scapy and produces
    periodic analysis updates.

    Attributes:
        interface: Network interface name.
        output_dir: Directory for output files.
        update_interval: Seconds between analysis updates.
        capture_rotation_sec: Seconds before rotating to new pcap file.
        label: Label prefix for output files.
    """

    def __init__(
        self,
        interface: str,
        output_dir: Path | str,
        update_interval: int = 5,
        capture_rotation_sec: int = 60,
        label: str = "live",
    ):
        """Initialize live capture.

        Args:
            interface: Network interface name (e.g., eth0, wlan0).
            output_dir: Directory for output CSV and HTML files.
            update_interval: Seconds between visualization updates.
            capture_rotation_sec: Seconds before rotating pcap files.
            label: Label prefix for output filenames.
        """
        self.interface = interface
        self.output_dir = Path(output_dir) if isinstance(output_dir, str) else output_dir
        self.update_interval = update_interval
        self.capture_rotation_sec = capture_rotation_sec
        self.label = label
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._buffer: List[PacketTuple] = []
        self._scapy_packets: List[Packet] = []
        self._pcap_counter = 0
        self._current_pcap_path: Optional[Path] = None
        self._last_rotation_time = 0.0
        self._sniffer: Optional[AsyncSniffer] = None

    def _ensure_output_dirs(self):
        """Create output directories for pcap files."""
        pcaps_dir = self.output_dir / "pcaps" / "live"
        pcaps_dir.mkdir(parents=True, exist_ok=True)
        return pcaps_dir

    def _get_next_pcap_path(self, pcaps_dir: Path) -> Path:
        """Generate next pcap file path.

        Args:
            pcaps_dir: Directory for pcap files.

        Returns:
            Path for next pcap file.
        """
        self._pcap_counter += 1
        return pcaps_dir / f"{self.label}_{self._pcap_counter:03d}.pcapng"

    def _rotate_pcap_if_needed(self, pcaps_dir: Path, current_time: float):
        """Rotate pcap file if rotation interval exceeded.

        Args:
            pcaps_dir: Directory for pcap files.
            current_time: Current timestamp.
        """
        if self._current_pcap_path is None:
            self._current_pcap_path = self._get_next_pcap_path(pcaps_dir)
            self._last_rotation_time = current_time
            return

        if current_time - self._last_rotation_time >= self.capture_rotation_sec:
            self._current_pcap_path = self._get_next_pcap_path(pcaps_dir)
            self._last_rotation_time = current_time

    def _packet_callback(self, pkt: Packet):
        """Process captured packet.

        Args:
            pkt: Scapy packet object.
        """
        if self._stop_event.is_set():
            return

        parsed = _parse_scapy_packet(pkt)
        if parsed is None:
            return

        current_time = time.time()

        with self._lock:
            self._buffer.append(parsed)
            self._scapy_packets.append(pkt)

        pcaps_dir = self._ensure_output_dirs()
        self._rotate_pcap_if_needed(pcaps_dir, current_time)

        if self._current_pcap_path:
            with self._lock:
                packets_to_write = list(self._scapy_packets)
                self._scapy_packets = []
            if packets_to_write:
                self._write_pcap(packets_to_write)

    def _write_pcap(self, packets: List[Packet]):
        """Write packets to pcap file.

        Args:
            packets: List of scapy packets.
        """
        if not packets:
            return

        try:
            from scapy.utils import PcapWriter
            with open(str(self._current_pcap_path), "ab") as f:
                pw = PcapWriter(f, sync=True)
                pw.write(packets)
                pw.flush()
        except Exception as e:
            print(f"Warning: pcap write error: {e}")

    def start(self) -> Iterable[List[PacketTuple]]:
        """Start live capture and yield periodic packet batches.

        Yields:
            List of PacketTuple objects captured since last update.
        """
        pcaps_dir = self._ensure_output_dirs()
        self._current_pcap_path = self._get_next_pcap_path(pcaps_dir)
        self._last_rotation_time = time.time()

        self._sniffer = AsyncSniffer(
            iface=self.interface,
            prn=self._packet_callback,
            store=False,
        )
        self._sniffer.start()

        try:
            while not self._stop_event.is_set():
                time.sleep(self.update_interval)

                with self._lock:
                    chunk = list(self._buffer)
                    self._buffer.clear()

                if chunk:
                    yield chunk

        finally:
            self.stop()

    def stop(self):
        """Stop the live capture."""
        self._stop_event.set()
        if self._sniffer:
            self._sniffer.stop()

    @staticmethod
    def get_available_interfaces() -> List[str]:
        """Get list of available network interfaces.

        Returns:
            List of interface names.
        """
        try:
            from scapy.all import get_if_list
            return get_if_list()
        except Exception:
            return []


def start_live_capture(
    interface: str,
    output_dir: Path | str,
    update_interval: int = 5,
    capture_rotation_sec: int = 60,
    label: str = "live",
) -> Iterable[List[PacketTuple]]:
    """Start live capture and return packet batch iterator.

    Args:
        interface: Network interface name.
        output_dir: Directory for output files.
        update_interval: Seconds between updates.
        capture_rotation_sec: Seconds before pcap rotation.
        label: Label prefix for outputs.

    Yields:
        List of PacketTuple objects per update interval.
    """
    capture = LiveCapture(
        interface=interface,
        output_dir=output_dir,
        update_interval=update_interval,
        capture_rotation_sec=capture_rotation_sec,
        label=label,
    )
    return capture.start()


class FlowTracker:
    """Track network flows with LRU eviction.

    Maintains per-flow packet history with sliding window and
    oldest-flow eviction when max capacity is reached.
    """

    def __init__(self, max_flows: int = 32):
        """Initialize flow tracker.

        Args:
            max_flows: Maximum number of active flows to track.
        """
        self.max_flows = max_flows
        self._flows: OrderedDict[FlowKey, List[PacketTuple]] = OrderedDict()
        self._flow_last_time: Dict[FlowKey, float] = {}

    def add_packets(self, packets: List[PacketTuple]) -> None:
        """Add packets to flows, creating new flows or updating existing.

        Args:
            packets: List of PacketTuple objects.
        """
        from .pcap_reader import canonical_flow_key

        for pkt in packets:
            ts, length, src, sport, dst, dport, proto = pkt
            if proto == "OTHER":
                continue

            key = canonical_flow_key(src, sport, dst, dport, proto)

            if key in self._flows:
                self._flows[key].append(pkt)
                self._move_to_end(key)
            else:
                if len(self._flows) >= self.max_flows:
                    self._evict_oldest()
                self._flows[key] = [pkt]

            self._flow_last_time[key] = ts

    def _move_to_end(self, key: FlowKey) -> None:
        """Move flow to end (most recently used).

        Args:
            key: Flow key to move.
        """
        self._flows.move_to_end(key)

    def _evict_oldest(self) -> None:
        """Evict the oldest (least recently used) flow."""
        if self._flows:
            oldest_key = next(iter(self._flows))
            del self._flows[oldest_key]
            if oldest_key in self._flow_last_time:
                del self._flow_last_time[oldest_key]

    def get_flow_names(self) -> List[str]:
        """Get list of all flow names (including stopped flows).

        Returns:
            List of formatted flow names.
        """
        return [format_flow_name(key) for key in self._flows.keys()]

    def get_flow_packets(self, flow_name: str) -> List[PacketTuple]:
        """Get packets for a specific flow.

        Args:
            flow_name: Formatted flow name.

        Returns:
            List of PacketTuple objects for the flow.
        """
        for key in self._flows.keys():
            if format_flow_name(key) == flow_name:
                return self._flows[key]
        return []

    def get_all_flow_keys(self) -> List[FlowKey]:
        """Get all flow keys.

        Returns:
            List of FlowKey tuples.
        """
        return list(self._flows.keys())

    def get_last_packet_time(self, flow_key: FlowKey) -> float:
        """Get last packet timestamp for a flow.

        Args:
            flow_key: Flow key.

        Returns:
            Last packet timestamp or 0.0 if no packets.
        """
        return self._flow_last_time.get(flow_key, 0.0)

    def get_flows_with_last_times(self) -> List[Tuple[str, float]]:
        """Get list of all flows with their last packet timestamps.

        Returns:
            List of (flow_name, last_packet_time) tuples.
        """
        result = []
        for key in self._flows.keys():
            flow_name = format_flow_name(key)
            last_time = self._flow_last_time.get(key, 0.0)
            result.append((flow_name, last_time))
        return result

    def clear_flow_data(self, flow_key: FlowKey) -> None:
        """Clear packet data from a flow but keep the flow entry.

        Used to prepare for zero-filled time series.

        Args:
            flow_key: Flow key to clear.
        """
        if flow_key in self._flows:
            self._flows[flow_key] = []

    def get_flow_packets_in_window(self, flow_name: str, window_start: float) -> List[PacketTuple]:
        """Get packets for a flow that are within the sliding window.

        Args:
            flow_name: Formatted flow name.
            window_start: Start of window (oldest packet to include).

        Returns:
            List of PacketTuple objects within the window.
        """
        for key in self._flows.keys():
            if format_flow_name(key) == flow_name:
                return [pkt for pkt in self._flows[key] if pkt[0] >= window_start]
        return []

    def prune_old_packets(self, window_start: float) -> None:
        """Remove packets older than window_start from all flows.

        Args:
            window_start: Start of window (packets older than this are removed).
        """
        for key in list(self._flows.keys()):
            self._flows[key] = [pkt for pkt in self._flows[key] if pkt[0] >= window_start]