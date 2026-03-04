from __future__ import annotations

import ipaddress
import logging
import socket
import time
from typing import Optional, Tuple

import psutil

from .constants import CONN_POLL_ATTEMPTS, CONN_POLL_INTERVAL


def parse_pool_url(url: str) -> Tuple[str, int]:
    clean = url
    for scheme in ("stratum+tcp://", "stratum+ssl://", "stratum://", "tcp://"):
        if clean.lower().startswith(scheme):
            clean = clean[len(scheme) :]
            break
    if ":" not in clean:
        raise ValueError(f"Не удалось разобрать URL пула: {url}")
    host, port_str = clean.rsplit(":", 1)
    return host, int(port_str)


def normalize_url(url: str) -> str:
    if "://" not in url:
        return f"stratum+tcp://{url}"
    return url


class NetworkMonitor:
    @staticmethod
    def get_local_ip() -> str:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("8.8.8.8", 80))
                return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"

    @staticmethod
    def resolve_host(host: str) -> str:
        try:
            ipaddress.ip_address(host)
            return host
        except ValueError:
            pass
        try:
            return socket.gethostbyname(host)
        except socket.gaierror:
            return "N/A"

    @staticmethod
    def check_port_reachable(host: str, port: int, timeout: float = 5.0) -> bool:
        try:
            resolved = socket.gethostbyname(host)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout)
                return sock.connect_ex((resolved, port)) == 0
        except (socket.gaierror, OSError):
            return False

    @staticmethod
    def get_miner_connections(
        pid: int,
        dst_host: str,
        dst_port: int,
    ) -> Tuple[Optional[str], Optional[int], Optional[str], Optional[int]]:
        dst_ip = NetworkMonitor.resolve_host(dst_host)
        try:
            proc = psutil.Process(pid)
            all_procs = [proc] + proc.children(recursive=True)
            for p in all_procs:
                try:
<<<<<<< HEAD
                    # В актуальных версиях psutil у процесса нет net_connections(),
                    # используется метод connections(kind="tcp").
                    for conn in p.connections(kind="tcp"):
=======
                    for conn in p.net_connections(kind="tcp"):
>>>>>>> b6a802c4fc621edffd009c7b4ae92fb9670b8803
                        if conn.status != psutil.CONN_ESTABLISHED:
                            continue
                        raddr = conn.raddr
                        if not raddr:
                            continue
                        if raddr.port == dst_port or raddr.ip == dst_ip:
                            laddr = conn.laddr
                            return (
                                laddr.ip if laddr else None,
                                laddr.port if laddr else None,
                                raddr.ip,
                                raddr.port,
                            )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        return None, None, None, None

    @staticmethod
    def poll_miner_connections(
        pid: int,
        dst_host: str,
        dst_port: int,
        attempts: int = CONN_POLL_ATTEMPTS,
        interval: float = CONN_POLL_INTERVAL,
    ) -> Tuple[Optional[str], Optional[int], Optional[str], Optional[int]]:
        for attempt in range(attempts):
            src_ip, src_port, d_ip, d_port = NetworkMonitor.get_miner_connections(
                pid, dst_host, dst_port
            )
            if src_ip is not None:
                return src_ip, src_port, d_ip, d_port
            logging.debug(
                "Соединение майнера ещё не установлено, попытка %d/%d",
                attempt + 1,
                attempts,
            )
            time.sleep(interval)
        return None, None, None, None
