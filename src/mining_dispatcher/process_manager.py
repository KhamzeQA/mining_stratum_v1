from __future__ import annotations

import logging
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

from .constants import BASE_DIR, TERM_WAIT_TIMEOUT
from .network import normalize_url, parse_pool_url


@dataclass
class MinerProcess:
    pool_cfg: Dict[str, Any]
    miner_cfg: Dict[str, Any]
    miner_name: str
    dry_run: bool = False
    _process: Optional[subprocess.Popen[Any]] = field(default=None, init=False, repr=False)

    def _build_args_trex(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        return [exe, "-a", algo, "-o", url, "-u", wallet, "-p", password]

    def _build_args_gminer(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        host, port = parse_pool_url(url)
        return [
            exe,
            "--algo",
            algo,
            "--server",
            host,
            "--port",
            str(port),
            "--user",
            wallet,
            "--pass",
            password,
        ]

    def _build_args_lolminer(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        
        # Извлекаем чистый хост и порт, отбрасывая stratum+tcp://
        host, port = parse_pool_url(url)
        clean_url = f"{host}:{port}"
        
        return [exe, "--algo", algo, "--pool", clean_url, "--user", wallet]

    def _build_args_srbminer(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        return [
            exe,
            "--disable-cpu",
            "--algorithm",
            algo,
            "--pool",
            url,
            "--wallet",
            wallet,
            "--password",
            password,
        ]

    def _build_args_xmrig(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        return [
            exe,
            "-o",
            url,
            "-u",
            wallet,
            "-p",
            password,
            "-a",
            algo,
            "--donate-level",
            "1",
            "--no-color",
        ]

    _BUILDERS = {
        "trex": _build_args_trex,
        "gminer": _build_args_gminer,
        "lolminer": _build_args_lolminer,
        "srbminer": _build_args_srbminer,
        "xmrig": _build_args_xmrig,
    }

    def _resolve_exe(self) -> str:
        exe = self.miner_cfg.get("executable", "")
        return str(Path(BASE_DIR / exe))

    def _get_algo(self) -> str:
        coin = self.pool_cfg["coin"].upper()
        algo_map: Dict[str, str] = self.miner_cfg.get("algo_map", {})

        if coin in algo_map:
            return algo_map[coin]

        if self.miner_name == "xmrig" and coin == "BTC":
            if "BTC" in algo_map:
                return algo_map["BTC"]
            if "XMR" in algo_map:
                logging.warning(
                    "Для xmrig монета BTC не найдена в algo_map, используем fallback XMR=%s",
                    algo_map["XMR"],
                )
                return algo_map["XMR"]

        raise ValueError(
            f"Майнер '{self.miner_name}' не поддерживает монету '{coin}'. "
            f"Доступные монеты: {list(algo_map.keys())}"
        )

    def _build_cmd(self) -> List[str]:
        builder = self._BUILDERS.get(self.miner_name)
        if builder is None:
            raise ValueError(f"Неизвестный майнер: '{self.miner_name}'")
        algo = self._get_algo()
        url = normalize_url(self.pool_cfg["url"])
        wallet = self.pool_cfg["wallet"]
        password = self.pool_cfg.get("password", "x")
        return builder(self, algo, url, wallet, password)

    def start(self) -> bool:
        exe_path = Path(self._resolve_exe())
        if not exe_path.exists():
            logging.warning("Исполняемый файл не найден: %s — сессия пропущена.", exe_path)
            return False

        cmd = self._build_cmd()
        logging.info("Запуск майнера '%s': %s", self.miner_name, " ".join(cmd))

        if self.dry_run:
            logging.info("[DRY-RUN] Реальный запуск пропущен.")
            return True

        try:
            creation_flags = 0
            if sys.platform == "win32":
                creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=str(exe_path.parent),
                creationflags=creation_flags,
            )
            logging.info("Майнер '%s' запущен, PID=%d", self.miner_name, self._process.pid)
            return True
        except OSError as exc:
            logging.error("Ошибка запуска майнера '%s': %s", self.miner_name, exc)
            return False

    def stop(self, timeout: float = TERM_WAIT_TIMEOUT) -> None:
        if self._process is None:
            return
        if self.dry_run:
            logging.info("[DRY-RUN] Завершение майнера пропущено.")
            self._process = None
            return

        pid = self._process.pid
        logging.info("Завершение майнера '%s' (PID=%d)...", self.miner_name, pid)
        try:
            parent = psutil.Process(pid)
            all_procs = [parent] + parent.children(recursive=True)
            for proc in all_procs:
                try:
                    proc.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            _, alive = psutil.wait_procs(all_procs, timeout=timeout)
            for proc in alive:
                try:
                    proc.kill()
                    logging.warning("Процесс PID=%d принудительно завершён.", proc.pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except psutil.NoSuchProcess:
            pass
        finally:
            self._process = None
            logging.info("Майнер '%s' остановлен.", self.miner_name)

    def is_alive(self) -> bool:
        return self._process is not None and self._process.poll() is None

    @property
    def pid(self) -> Optional[int]:
        return self._process.pid if self._process else None
