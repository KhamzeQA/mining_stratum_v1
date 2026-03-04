# Config Reference

Файл конфигурации задает поведение диспетчера и список пулов/майнеров.

## Корневые секции

- `dispatcher`
- `miners`
- `pools`

## `dispatcher`

- `mining_duration` (number, минуты): длительность сессии на пул.
- `cooldown_period` (number, минуты): пауза между пулами.
- `loop` (bool): бесконечная ротация (`true`) или один проход (`false`).
- `log_format` (`csv` | `json`): формат отчета.
- `report_file` (string): имя файла отчета, поддерживает шаблоны:
  - `{date}` -> `YYYYMMDD`
  - `{datetime}` -> `YYYYMMDD_HHMMSS`
- `log_file` (string): файл runtime-логов.

## `miners`

Каждый ключ майнера содержит:

- `executable` — путь к бинарнику майнера.
- `algo_map` — соответствие `COIN -> algorithm`.

Пример:

```yaml
miners:
  xmrig:
    executable: miners/xmrig/xmrig
    algo_map:
      XMR: rx/0
      BTC: rx/0
```

## `pools`

Список объектов сессий в порядке ротации.

Поля:

- `name` — читаемое имя сессии.
- `coin` — тикер монеты (например `ETC`, `RVN`, `XMR`, `BTC`).
- `url` — адрес пула:
  - `host:port`
  - `stratum+tcp://host:port`
  - `stratum+ssl://host:port`
  - `stratum://host:port`
  - `tcp://host:port`
- `wallet` — логин/кошелек/worker.
- `password` — пароль пула.
- `miner` — ключ майнера из секции `miners`.

Пример:

```yaml
pools:
  - name: ETC_2miners
    coin: ETC
    url: etc.2miners.com:1010
    wallet: 0x...worker
    password: x
    miner: trex
```

## Валидация

При старте диспетчер проверяет:

- наличие секций `dispatcher`, `miners`, `pools`;
- что `pools` не пуст;
- обязательные поля в каждом пуле: `name`, `coin`, `url`, `wallet`, `miner`;
- что `pool.miner` существует в `miners`.

## Примечания по OS

- Windows: используйте `.exe` пути в `executable`.
- Linux/Ubuntu: используйте Linux-бинарники (без `.exe`) и `chmod +x`.
