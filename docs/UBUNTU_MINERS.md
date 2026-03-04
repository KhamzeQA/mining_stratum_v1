## Linux‑майнеры и запуск под Ubuntu

Этот проект поддерживает запуск под Windows и Linux. Для Ubuntu отдельный набор бинарников хранится в каталоге `miners_linux/`, чтобы не конфликтовать с Windows‑версиями в `miners/`.

### Структура для Ubuntu

- `miners_linux/trex/t-rex` — T‑Rex (NVIDIA, etchash/kawpow/autolykos2/firopow и др.)
- `miners_linux/gminer/miner` — GMiner (AMD+NVIDIA)
- `miners_linux/lolminer/lolMiner` — lolMiner (AMD+NVIDIA)
- `miners_linux/SRBMiner-Multi/SRBMiner-MULTI` — SRBMiner‑Multi (AMD+NVIDIA+CPU)
- `miners_linux/xmrig/xmrig` — XMRig (CPU, RandomX/RX, KawPow)

Все пути в секции `miners` файла `config_ubuntu.yaml` заданы относительно корня проекта и указывают именно на эти бинарники.

### Установка майнеров под Ubuntu

1. Убедитесь, что в системе есть `wget` и `tar`.
2. Из корня проекта выполните:

```bash
bash scripts/download_linux_miners.sh
```

Скрипт скачает актуальные версии:

- T‑Rex 0.26.8 для Linux x64
- GMiner 3.44 для Linux x64
- lolMiner 1.98a для Linux x64
- SRBMiner‑Multi 3.1.8 для Linux x64
- XMRig 6.25.0 (linux static x64)

и разложит бинарники в `miners_linux/...` с корректными именами файлов.

> Важно: скрипт всегда может быть пересоздан для обновления майнеров на более новые версии — просто запустите его ещё раз.

### Использование `config_ubuntu.yaml`

Для Ubuntu используется конфиг:

- `config_ubuntu.yaml`

В секции `dispatcher` настроены:

- `mining_duration` — длительность одной сессии в минутах (по умолчанию 1 минута для быстрых тестов)
- `cooldown_period` — пауза между сессиями (в минутах)
- `loop: false` — однократный проход по списку пулов

Секции:

- `miners` — описание майнеров (пути `executable` и `algo_map` для монет)
- `pools` — список пулов: монета, URL, кошелёк, пароль и привязка к майнеру

### Запуск под Ubuntu

**Dry‑run (без реального майнинга):**

```bash
python dispatcher.py --config config_ubuntu.yaml --dry-run --once
```

- Проверяется разбор конфига
- Формируются командные строки вызова майнеров
- Пишется отчёт `mining_report_{date}.csv` с событиями `Start/Stop`, но бинарники реально не запускаются

**Короткий реальный прогон:**

```bash
python dispatcher.py --config config_ubuntu.yaml --once
```

- Последовательно запускаются все пулы из `pools`
- Для каждого пула диспетчер:
  - пингует stratum‑адрес
  - стартует соответствующий майнер из `miners_linux/...`
  - отслеживает длительность сессии
  - записывает события в отчёт `mining_report_{date}.csv`

При необходимости вы можете увеличить `mining_duration` в `config_ubuntu.yaml` до рабочих значений (например, 10–30 минут), когда убедитесь, что всё работает корректно.

