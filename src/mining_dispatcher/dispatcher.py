from __future__ import annotations

import itertools
import logging
import signal
import sys
import time
from typing import Any, Dict, List, Optional

from .config import render_report_filename
from .constants import CONN_POLL_ATTEMPTS
from .network import NetworkMonitor, parse_pool_url
from .process_manager import MinerProcess
from .reporter import Reporter


class Dispatcher:
    def __init__(self, config: Dict[str, Any], base_dir: str, dry_run: bool = False) -> None:
        self.config = config
        self.base_dir = base_dir
        self.dry_run = dry_run

        disp = config["dispatcher"]
        self.mining_duration = float(disp.get("mining_duration", 30)) * 60
        self.cooldown_period = float(disp.get("cooldown_period", 1)) * 60
        self.loop = bool(disp.get("loop", True))
        log_format = disp.get("log_format", "csv")
        report_pattern = disp.get("report_file", "mining_report_{date}.csv")
        report_file = render_report_filename(report_pattern)

        self.reporter = Reporter(report_file=f"{base_dir}/{report_file}", log_format=log_format)
        self.net = NetworkMonitor()
        self.inner_ip = self.net.get_local_ip()
        self.current_miner: Optional[MinerProcess] = None

        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum: int, frame: Any) -> None:
        logging.info("Получен сигнал %d — завершение диспетчера...", signum)
        if self.current_miner:
            self.current_miner.stop()
        sys.exit(0)

    def run(self, once: bool = False) -> None:
        pools: List[Dict[str, Any]] = self.config["pools"]
        miners_cfg: Dict[str, Any] = self.config["miners"]
        pool_iter = iter(pools) if (once or not self.loop) else itertools.cycle(pools)

        logging.info(
            "Диспетчер запущен. Режим: %s | Длительность сессии: %.0f мин | Cooldown: %.0f мин | Пулов: %d",
            "once" if (once or not self.loop) else "loop",
            self.mining_duration / 60,
            self.cooldown_period / 60,
            len(pools),
        )

        for pool_cfg in pool_iter:
            miner_name = pool_cfg["miner"]
            miner_cfg = miners_cfg[miner_name]
            try:
                self._run_pool_session(pool_cfg, miner_name, miner_cfg)
            except KeyboardInterrupt:
                logging.info("Прерывание пользователем.")
                break
            except Exception as exc:
                logging.exception("Необработанная ошибка в сессии '%s': %s", pool_cfg["name"], exc)
                self.reporter.log_event(
                    event="Error",
                    coin=pool_cfg["coin"],
                    pool_url=pool_cfg["url"],
                    inner_ip=self.inner_ip,
                    duration=0,
                )

    def _run_pool_session(
        self,
        pool_cfg: Dict[str, Any],
        miner_name: str,
        miner_cfg: Dict[str, Any],
    ) -> None:
        coin = pool_cfg["coin"]
        pool_url = pool_cfg["url"]
        pool_name = pool_cfg["name"]

        logging.info("=" * 60)
        logging.info("Сессия: %s | Монета: %s | Майнер: %s", pool_name, coin, miner_name)

        if self.current_miner and self.current_miner.is_alive():
            logging.warning("Обнаружен активный предыдущий майнер, выполняем принудительное переключение.")
            self.current_miner.stop()
            self.current_miner = None

        host, port = parse_pool_url(pool_url)
        dst_ip = self.net.resolve_host(host)

        if not self.dry_run:
            logging.info("Проверка доступности %s:%d...", host, port)
            if not self.net.check_port_reachable(host, port):
                logging.warning("Порт %s:%d недоступен — пропускаем сессию.", host, port)
                self.reporter.log_event(
                    event="Skip",
                    coin=coin,
                    pool_url=pool_url,
                    inner_ip=self.inner_ip,
                    dst_ip=dst_ip,
                    dst_port=port,
                )
                return

        miner = MinerProcess(pool_cfg=pool_cfg, miner_cfg=miner_cfg, miner_name=miner_name, dry_run=self.dry_run)
        self.current_miner = miner
        start_time = time.time()

        if not miner.start():
            self.reporter.log_event(
                event="Error",
                coin=coin,
                pool_url=pool_url,
                inner_ip=self.inner_ip,
                dst_ip=dst_ip,
                dst_port=port,
                duration=0,
            )
            self.current_miner = None
            return

        self.reporter.log_event(
            event="Start",
            coin=coin,
            pool_url=pool_url,
            inner_ip=self.inner_ip,
            dst_ip=dst_ip,
            dst_port=port,
        )

        src_ip: Optional[str] = None
        src_port: Optional[int] = None
        actual_dst_ip: Optional[str] = None
        actual_dst_port: Optional[int] = None

        network_pid = miner.network_pid
        if network_pid and not self.dry_run:
            src_ip, src_port, actual_dst_ip, actual_dst_port = self.net.poll_miner_connections(
                network_pid,
                host,
                port,
                attempts=CONN_POLL_ATTEMPTS,
            )
            if src_ip:
                logging.info("TCP-соединение: %s:%s -> %s:%s", src_ip, src_port, actual_dst_ip, actual_dst_port)
            else:
                logging.warning("TCP-соединение майнера не найдено (порт не определён).")

        elapsed = time.time() - start_time
        remaining = max(0.0, self.mining_duration - elapsed)
        if self.dry_run:
            logging.info("[DRY-RUN] Имитируем сессию %.0f сек.", self.mining_duration)
            time.sleep(min(self.mining_duration, 5))
        else:
            self._interruptible_sleep(remaining, miner)

        duration = round(time.time() - start_time, 1)
        miner.stop()
        self.current_miner = None

        self.reporter.log_event(
            event="Stop",
            coin=coin,
            pool_url=pool_url,
            inner_ip=self.inner_ip,
            src_ip=src_ip or "N/A",
            src_port=src_port,
            dst_ip=actual_dst_ip or dst_ip,
            dst_port=actual_dst_port or port,
            duration=duration,
        )

        if self.cooldown_period > 0:
            logging.info("Cooldown %.0f сек...", self.cooldown_period)
            time.sleep(self.cooldown_period)

    @staticmethod
    def _interruptible_sleep(seconds: float, miner: MinerProcess) -> None:
        deadline = time.time() + seconds
        check_interval = 10.0
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            time.sleep(min(check_interval, remaining))
            if not miner.is_alive():
                logging.warning("Процесс майнера неожиданно завершился.")
                break
