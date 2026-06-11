# Mining Dispatcher

Универсальный Python-диспетчер для ротации CLI-майнеров по расписанию из YAML-конфига.

## Возможности

- Ротация по пулам с параметрами `mining_duration` и `cooldown_period`.
- Поддержка нескольких майнеров: T-Rex, GMiner, lolMiner, SRBMiner, XMRig, cpuminer.
- Поддержка протоколов пула через поле `protocol`: `stratum_v1` (по умолчанию) и `stratum_v2`.
- Для `stratum_v2` — запуск локального translation proxy (`stratum2-proxy`) и маршрутизация майнера на `127.0.0.1:3333`.
- Проверка доступности пула перед запуском сессии.
- Мягкая/жесткая остановка процессов (`terminate` -> `kill` при таймауте).
- Логирование событий в CSV или JSON (`Start`, `Stop`, `Error`, `Skip`).
- Определение сетевых параметров сессии (`Src/Dst IP/Port`) через `psutil`.

## Структура проекта

- `config.yaml` — основной конфиг (Windows).
- `config_ubuntu.yaml` — конфиг для Linux/Ubuntu.
- `src/mining_dispatcher/` — код приложения.
- `tests/` — автотесты.
- `docs/CONFIG.md` — детальное описание полей конфигов.
- `docs/OPERATIONS.md` — runbook (эксплуатация и troubleshooting).
- `docs/UBUNTU_MINERS.md` — установка и структура майнеров под Ubuntu.

## Требования

- Python 3.11+ (рекомендуется 3.12).
- Установленные бинарники майнеров (под вашу ОС).

## Установка

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Быстрый запуск

```bash
# Windows-конфиг
python dispatcher.py --config config.yaml

# Ubuntu-конфиг
python dispatcher.py --config config_ubuntu.yaml

# Однократный проход по всем пулам
python dispatcher.py --config config.yaml --once

# Проверка без реального запуска майнеров
python dispatcher.py --config config.yaml --dry-run --once
```

## Stratum V2 (через proxy)

Для V2-сессий диспетчер использует `stratum2-proxy` и автоматически выполняет цепочку:

1. Генерирует `proxy-config.toml` в корне проекта.
2. Запускает proxy командой `./stratum2-proxy -c proxy-config.toml`.
3. Направляет майнер на локальный endpoint `stratum+tcp://127.0.0.1:3333`.

Минимальный пример пула для V2:

```yaml
- name: Stratum_V2_Braiins_BTC
  coin: BTC
  protocol: stratum_v2
  url: "stratum2+tcp://v2.stratum.braiins.com:3336"
  wallet: "your_wallet.worker"
  password: "x"
  miner: cpuminer
```

Пример майнера для SHA-256 (`config_ubuntu.yaml`):

```yaml
cpuminer:
  executable: "miners_linux/cpuminer/cpuminer-opt-kudaraidee/binaries/cpuminer-sse2"
  algo_map:
    BTC: "sha256d"
```

Важно:
- `stratum2-proxy` должен лежать в корне проекта и быть исполняемым.
- Если proxy завершается на старте, причина пишется в лог (`CRITICAL`) с фрагментом `stderr`.

## Формат отчета

По умолчанию используется CSV с колонками:

- `Timestamp`
- `Event`
- `Coin`
- `Pool URL`
- `Inner Src IP`
- `Src IP`
- `Src Port`
- `Dst IP`
- `Dst Port`
- `Duration`

Имя файла отчета поддерживает шаблоны:

- `mining_report_{date}.csv`
- `mining_report_{datetime}.csv`

## Проверки качества

```bash
ruff check .
mypy src
pytest -q
```

## CI

GitHub Actions workflow запускает:

- `ruff check`
- `mypy src`
- `pytest`

См. `.github/workflows/ci.yml`.

## Безопасность и практические замечания

- Не храните реальные приватные ключи/seed-фразы в репозитории.
- Для production запускайте под отдельным пользователем/контейнером.
- Контролируйте права на исполняемые файлы майнеров.
- Периодически проверяйте `mining_dispatcher.log` и метрики rejected/stale share.
