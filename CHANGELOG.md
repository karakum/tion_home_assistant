# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.08] - 2026-12-02
### Fixed
- Climate переведён на native-API температур (`native_temperature_unit`, `native_current_temperature`, `native_target_temperature`) — убраны deprecation-предупреждения Home Assistant (свойства перестанут работать в 2027.11)

## [2.07] - 2026-12-02
### Changed
- Интеграция переведена на `DataUpdateCoordinator`: данные Tion запрашиваются один раз на интервал, все сущности получают их из общего кэша
- Сущности больше не опрашивают облако самостоятельно (`should_poll = False`)
- Добавлена выгрузка интеграции (`async_unload_entry`) с остановкой координатора и отложенных отправок пресетов
- После отправки пресета координатор обновляется сразу, не дожидаясь следующего интервала
- Обновлена библиотека `tion` до 1.32

## [2.06] - 2026-12-02
### Fixed
- Числовые сущности (сенсоры, number, climate) не падают на значениях `unknown`/`NaN` от API
- `binary_sensor` корректно обрабатывает отсутствующее значение скорости
- Убрана запись токена авторизации в лог

### Changed
- Обновлена библиотека `tion` до 1.31

## [2.00] - 2024-02-16
- интеграция переписана для конфигурирования в UI

## [1.03] - 2022-11-10
### Added
- библиотека Tion обновлена до 1.28. Исправлена работа 4S с нагревателем

## [1.02] - 2022-11-10
### Added
- библиотека Tion обновлена до 1.27

## [1.01] - 2022-11-10
### Added
- добавлена поддержка HVAC_MODE_OFF, версия библиотеки tion обновлена до 1.26
