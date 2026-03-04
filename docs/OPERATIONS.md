# Operations Runbook

## Запуск

```bash
python dispatcher.py --config config.yaml
```

Полезные режимы:

```bash
python dispatcher.py --config config.yaml --once
python dispatcher.py --config config.yaml --dry-run --once
```

## Остановка

- `Ctrl + C` в терминале с процессом.
- Диспетчер перехватывает сигнал и завершает активный майнер корректно.

## Где смотреть состояние

- Runtime лог: `mining_dispatcher.log`
- Отчет: `mining_report_*.csv` или JSON (зависит от `log_format`)

## Интерпретация событий отчета

- `Start` — сессия успешно запущена.
- `Stop` — сессия завершена, есть `Duration`.
- `Skip` — сессия пропущена (например, порт недоступен).
- `Error` — ошибка запуска/сессии.

## Быстрая диагностика

1. **Пул недоступен**
   - Симптом: `Skip`, сообщение про недоступный порт.
   - Проверка: host/port, firewall, DNS.

2. **Майнер не стартует**
   - Симптом: `Error`, `FileNotFoundError` или отсутствие бинарника.
   - Проверка: путь `miners.<name>.executable`, права на запуск.

3. **Нет сетевых полей Src/Dst**
   - Симптом: `Src IP/Port` = `N/A`.
   - Причина: соединение не успело установиться или процесс недоступен для опроса.

4. **Неверная монета для майнера**
   - Симптом: ошибка вида `не поддерживает монету`.
   - Исправление: добавить mapping в `algo_map`.

## Рекомендации для production

- Запускать через process manager (systemd/supervisor).
- Ротировать логи (logrotate на Linux).
- Мониторить долю rejected/stale share на стороне пулов.
- Хранить конфиги с секретами вне публичного репозитория.
