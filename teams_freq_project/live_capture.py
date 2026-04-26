"""Live network capture utilities using scapy."""

from __future__ import annotations
import socket
import threading
import time
from pathlib import Path
from typing import Iterable, List, Tuple, Optional
from scapy.all import AsyncSniffer, Packet, IP, TCP, UDP
from scapy.layers.inet6 import IPv6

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