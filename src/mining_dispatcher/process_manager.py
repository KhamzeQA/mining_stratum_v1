from __future__ import annotations

import logging
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

from .constants import BASE_DIR, TERM_WAIT_TIMEOUT
from .network import normalize_url, parse_pool_url

SV2_PROTOCOL = "stratum_v2"
SV2_LOCAL_HOST = "127.0.0.1"
SV2_LOCAL_PORT = 3333
SV2_LOCAL_URL = f"stratum+tcp://{SV2_LOCAL_HOST}:{SV2_LOCAL_PORT}"
STARTUP_CHECK_TIMEOUT = 2.0
PROXY_READY_TIMEOUT = 5.0
PROXY_READY_INTERVAL = 0.2
STOP_WAIT_TIMEOUT = 3.0
STDERR_PREVIEW_LINES = 20
PROXY_CONFIG_FILENAME = "proxy-config.toml"
PROXY_AUTHORITY_PUBKEY = "9awtMD5KQgvRUh2yFbjVeT7b6hjipWcAsQHd6wEhgtDT9soosna"


@dataclass
class MinerProcess:
    pool_cfg: Dict[str, Any]
    miner_cfg: Dict[str, Any]
    miner_name: str
    dry_run: bool = False
    _process: Optional[subprocess.Popen[Any]] = field(default=None, init=False, repr=False)
    _proxy_process: Optional[subprocess.Popen[Any]] = field(default=None, init=False, repr=False)
    _stderr_files: List[Path] = field(default_factory=list, init=False, repr=False)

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
    
    def _build_args_cpuminer(self, algo: str, url: str, wallet: str, password: str) -> List[str]:
        exe = self._resolve_exe()
        return [exe, "-a", algo, "-o", url, "-u", wallet, "-p", password]

    _BUILDERS = {
        "trex": _build_args_trex,
        "gminer": _build_args_gminer,
        "lolminer": _build_args_lolminer,
        "srbminer": _build_args_srbminer,
        "xmrig": _build_args_xmrig,
        "cpuminer": _build_args_cpuminer,
    }

    def _resolve_exe(self) -> str:
        exe = self.miner_cfg.get("executable", "")
        return str(Path(BASE_DIR / exe))

    def _requires_sv2_proxy(self) -> bool:
        return self.pool_cfg.get("protocol", "stratum_v1") == SV2_PROTOCOL

    def _proxy_exe_path(self) -> Path:
        return BASE_DIR / "stratum2-proxy"

    def _proxy_config_path(self) -> Path:
        return BASE_DIR / PROXY_CONFIG_FILENAME

    @staticmethod
    def _toml_string(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def _write_proxy_config(self) -> Path:
        host, port = parse_pool_url(self.pool_cfg["url"])
        wallet = self.pool_cfg["wallet"]
        config_path = self._proxy_config_path()
        config_text = (
            f'downstream_address = "{SV2_LOCAL_HOST}"\n'
            f"downstream_port = {SV2_LOCAL_PORT}\n"
            "min_supported_version = 2\n"
            "max_supported_version = 2\n"
            "downstream_extranonce2_size = 4\n"
            f'user_identity = "{self._toml_string(wallet)}"\n'
            "aggregate_channels = true\n"  # <--- Добавили агрегацию каналов
            "\n"
            "[downstream_difficulty_config]\n"
            "min_individual_miner_hashrate = 1000000.0\n"
            "shares_per_minute = 6.0\n"
            "enable_vardiff = false\n"
            "job_keepalive_interval_secs = 30\n"  # <--- Теперь он логично управляет заданиями майнеров!
            "\n"
            "[[upstreams]]\n"
            f'address = "{self._toml_string(host)}"\n'
            f"port = {port}\n"
            f'authority_pubkey = "{PROXY_AUTHORITY_PUBKEY}"\n'
        )
        config_path.write_text(config_text, encoding="utf-8")
        return config_path

    def _build_proxy_cmd(self) -> List[str]:
        return ["./stratum2-proxy", "-c", PROXY_CONFIG_FILENAME]

    def _get_miner_url(self) -> str:
        if self._requires_sv2_proxy():
            return SV2_LOCAL_URL
        return normalize_url(self.pool_cfg["url"])

    @staticmethod
    def _creation_flags() -> int:
        if sys.platform == "win32":
            return subprocess.CREATE_NEW_PROCESS_GROUP
        return 0

    def _popen_with_stderr_capture(
        self,
        cmd: List[str],
        cwd: Path,
        process_label: str,
    ) -> tuple[Optional[subprocess.Popen[Any]], Optional[Path]]:
        stderr_file = tempfile.NamedTemporaryFile(
            prefix="mining_dispatcher_",
            suffix=".stderr",
            delete=False,
        )
        stderr_path = Path(stderr_file.name)
        self._stderr_files.append(stderr_path)
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=stderr_file,
                cwd=str(cwd),
                creationflags=self._creation_flags(),
            )
            return process, stderr_path
        except OSError as exc:
            logging.error("Ошибка запуска процесса '%s': %s", process_label, exc)
            return None, stderr_path
        finally:
            stderr_file.close()

    def _stderr_preview(self, stderr_path: Optional[Path]) -> str:
        if stderr_path is None or not stderr_path.exists():
            return ""
        try:
            lines = stderr_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return ""
        return "\n".join(lines[:STDERR_PREVIEW_LINES]).strip()

    def _check_startup_failure(
        self,
        process: subprocess.Popen[Any],
        stderr_path: Optional[Path],
        process_label: str,
    ) -> bool:
        try:
            returncode = process.wait(timeout=STARTUP_CHECK_TIMEOUT)
        except subprocess.TimeoutExpired:
            return False

        stderr_text = self._stderr_preview(stderr_path)
        if returncode != 0:
            logging.critical(
                "Процесс '%s' завершился сразу после старта, code=%d. stderr:\n%s",
                process_label,
                returncode,
                stderr_text or "<stderr пуст>",
            )
        else:
            logging.error("Процесс '%s' завершился сразу после старта без ошибки.", process_label)
        return True

    def _wait_for_proxy_ready(self) -> bool:
        deadline = time.time() + PROXY_READY_TIMEOUT
        while time.time() < deadline:
            if self._proxy_process is None:
                return False
            if self._proxy_process.poll() is not None:
                logging.critical(
                    "Прокси 'stratum2-proxy' завершился до готовности, code=%s.",
                    self._proxy_process.returncode,
                )
                return False
            try:
                with socket.create_connection((SV2_LOCAL_HOST, SV2_LOCAL_PORT), timeout=0.5):
                    logging.info("Прокси 'stratum2-proxy' слушает %s:%d", SV2_LOCAL_HOST, SV2_LOCAL_PORT)
                    return True
            except OSError:
                time.sleep(PROXY_READY_INTERVAL)
        logging.critical(
            "Прокси 'stratum2-proxy' не поднял локальный порт %s:%d за %.0f сек.",
            SV2_LOCAL_HOST,
            SV2_LOCAL_PORT,
            PROXY_READY_TIMEOUT,
        )
        return False

    def _start_proxy(self) -> bool:
        proxy_path = self._proxy_exe_path()
        if not proxy_path.exists():
            logging.warning("Исполняемый файл прокси не найден: %s — сессия пропущена.", proxy_path)
            return False

        try:
            self._write_proxy_config()
        except OSError as exc:
            logging.error("Не удалось создать конфиг прокси '%s': %s", self._proxy_config_path(), exc)
            return False

        cmd = self._build_proxy_cmd()
        logging.info("Запуск прокси 'stratum2-proxy': %s", " ".join(cmd))
        process, stderr_path = self._popen_with_stderr_capture(cmd, BASE_DIR, "stratum2-proxy")
        if process is None:
            self._cleanup_proxy_config()
            return False

        self._proxy_process = process
        if self._check_startup_failure(process, stderr_path, "stratum2-proxy"):
            self._proxy_process = None
            self._cleanup_proxy_config()
            self._cleanup_stderr_files()
            return False

        logging.info("Прокси 'stratum2-proxy' запущен, PID=%d", process.pid)
        if not self._wait_for_proxy_ready():
            self._stop_process_tree(process, "stratum2-proxy", timeout=STOP_WAIT_TIMEOUT)
            self._proxy_process = None
            self._cleanup_proxy_config()
            self._cleanup_stderr_files()
            return False
        return True

    def _stop_process_tree(
        self,
        process: subprocess.Popen[Any],
        process_label: str,
        timeout: float = STOP_WAIT_TIMEOUT,
    ) -> None:
        pid = process.pid
        logging.info("Завершение процесса '%s' (PID=%d)...", process_label, pid)
        try:
            parent = psutil.Process(pid)
            all_procs = [parent] + parent.children(recursive=True)
            for proc in all_procs:
                try:
                    proc.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                _, alive = psutil.wait_procs(all_procs, timeout=0)
                for proc in alive:
                    try:
                        proc.kill()
                        logging.warning("Процесс PID=%d принудительно завершён.", proc.pid)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                try:
                    process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    logging.warning("Процесс '%s' не подтвердил завершение после kill().", process_label)
        except psutil.NoSuchProcess:
            pass

    def _cleanup_stderr_files(self) -> None:
        for stderr_path in self._stderr_files:
            try:
                stderr_path.unlink(missing_ok=True)
            except OSError as exc:
                logging.debug("Не удалось удалить временный stderr-файл %s: %s", stderr_path, exc)
        self._stderr_files.clear()

    def _cleanup_proxy_config(self) -> None:
        config_path = self._proxy_config_path()
        try:
            config_path.unlink(missing_ok=True)
        except OSError as exc:
            logging.debug("Не удалось удалить конфиг прокси %s: %s", config_path, exc)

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
        url = self._get_miner_url()
        wallet = self.pool_cfg["wallet"]
        password = self.pool_cfg.get("password", "x")
        return builder(self, algo, url, wallet, password)

    def start(self) -> bool:
        exe_path = Path(self._resolve_exe())
        if not exe_path.exists():
            logging.warning("Исполняемый файл не найден: %s — сессия пропущена.", exe_path)
            return False

        if self.dry_run:
            logging.info("[DRY-RUN] Реальный запуск пропущен.")
            return True

        if self._requires_sv2_proxy() and not self._start_proxy():
            self._cleanup_stderr_files()
            return False

        cmd = self._build_cmd()
        logging.info("Запуск майнера '%s': %s", self.miner_name, " ".join(cmd))

        try:
            process, stderr_path = self._popen_with_stderr_capture(cmd, exe_path.parent, self.miner_name)
            if process is None:
                if self._proxy_process is not None:
                    self._stop_process_tree(self._proxy_process, "stratum2-proxy", timeout=STOP_WAIT_TIMEOUT)
                    self._proxy_process = None
                self._cleanup_proxy_config()
                self._cleanup_stderr_files()
                return False
            self._process = process
            if self._check_startup_failure(process, stderr_path, self.miner_name):
                self._process = None
                if self._proxy_process is not None:
                    self._stop_process_tree(self._proxy_process, "stratum2-proxy", timeout=STOP_WAIT_TIMEOUT)
                    self._proxy_process = None
                self._cleanup_proxy_config()
                self._cleanup_stderr_files()
                return False
            logging.info("Майнер '%s' запущен, PID=%d", self.miner_name, self._process.pid)
            return True
        except OSError as exc:
            logging.error("Ошибка запуска майнера '%s': %s", self.miner_name, exc)
            if self._proxy_process is not None:
                self._stop_process_tree(self._proxy_process, "stratum2-proxy", timeout=STOP_WAIT_TIMEOUT)
                self._proxy_process = None
            self._cleanup_proxy_config()
            self._cleanup_stderr_files()
            return False

    def stop(self, timeout: float = TERM_WAIT_TIMEOUT) -> None:
        if self._process is None and self._proxy_process is None:
            self._cleanup_proxy_config()
            self._cleanup_stderr_files()
            return
        if self.dry_run:
            logging.info("[DRY-RUN] Завершение майнера пропущено.")
            self._process = None
            self._proxy_process = None
            self._cleanup_proxy_config()
            self._cleanup_stderr_files()
            return

        if self._process is not None:
            self._stop_process_tree(self._process, self.miner_name, timeout=timeout)
            self._process = None
            logging.info("Майнер '%s' остановлен.", self.miner_name)
        if self._proxy_process is not None:
            self._stop_process_tree(self._proxy_process, "stratum2-proxy", timeout=STOP_WAIT_TIMEOUT)
            self._proxy_process = None
            logging.info("Прокси 'stratum2-proxy' остановлен.")
        self._cleanup_proxy_config()
        self._cleanup_stderr_files()

    def is_alive(self) -> bool:
        miner_alive = self._process is not None and self._process.poll() is None
        if self._requires_sv2_proxy():
            proxy_alive = self._proxy_process is not None and self._proxy_process.poll() is None
            return miner_alive and proxy_alive
        return miner_alive

    @property
    def pid(self) -> Optional[int]:
        return self._process.pid if self._process else None

    @property
    def network_pid(self) -> Optional[int]:
        if self._requires_sv2_proxy() and self._proxy_process is not None:
            return self._proxy_process.pid
        return self.pid
