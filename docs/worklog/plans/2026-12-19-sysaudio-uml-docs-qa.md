# Задание тестеру: UML-диаграммы (Mermaid) в документации

Адресат: tester
Проект: `D:\Projects\sysaudio-transcribe` (git, ветка `main`; не коммитить/не пушить)
Дата: 2026-12-19
Связанное задание: `docs/worklog/plans/2026-12-19-sysaudio-uml-docs-dev.md`
Дизайн: `docs/2026-12-11-system-audio-transcribe-design.md`

Цикл: 1/2

## Что проверять (порядок и акценты)
Доказательства — текстом (вывод команд/скриптов). Скриншоты не нужны.

### P1. Состав и структура
- `docs/uml.md` существует, на русском; блоки ```mermaid: `flowchart` (компоненты/
  развёртывание), `classDiagram`, два `sequenceDiagram` (рабочий цикл и первый запуск
  `run.cmd`), `stateDiagram-v2`; все заборчики ``` закрыты; пояснения текстом есть.
- `README.md` содержит рабочую ссылку на `docs/uml.md` (файл по ссылке существует).

### P2. Синтаксис Mermaid
- Попытаться реально отрендерить каждый mermaid-блок: `mmdc`/mermaid-cli или
  `npx -y @mermaid-js/mermaid-cli`, либо mermaid.ink (POST/GET base64) при наличии сети.
  Если инструмент недоступен — зафиксировать это и выполнить статическую проверку:
  баланс `subgraph`/`end`, кавычек в подписях узлов, скобок; в `sequenceDiagram` нет `;`
  в сообщениях; нет недопустимых для Mermaid символов. Ошибки синтаксиса = FAIL.
- Проверить, что блоки не содержат PlantUML/картинок и не требуют плагинов.

### P3. Соответствие коду (выборочно, но строго)
- Классы/поля/методы на `classDiagram` существуют в `main.py` (`App`: `_start`, `_stop`,
  `_capture_loop`, `_recognize_loop`, `_poll`, `_render_status`, `_render_buttons`,
  `_transcribe_file`, `_append_text`, `_copy_all`, `_save`, `_clear` и поля, которые
  указаны), `audio_capture.py` (`LoopbackCapture`, `Segmenter`), `transcriber.py`
  (`Transcriber`, `load`, `transcribe`, `_create`, `_warm_up`). Несуществующих имён нет.
- Sequence «рабочий цикл»: модель грузится лениво при первом старте (`_recognize_loop` →
  `load()`), фолбэк на CPU `int8` при ошибке CUDA, текст идёт через `_events` → `_poll`,
  кнопки переключаются `_render_buttons`; «Стоп» останавливает потоки.
- Sequence «первый запуск»: порядок uv → `.venv` → зависимости → `prepare_model.py` →
  `main.py` соответствует `run.cmd`; модель качается с HuggingFace в кэш, при недоступности
  — ошибка без окна.
- State diagram: «остановлено» = Старт активна / Стоп неактивна; «слушаю» = наоборот;
  ветки отказа захвата и ошибки распознавания ведут в остановленное состояние; `--file`
  не переводит в «слушаю».

### P4. Рабочая копия и регрессия
- `git status --short` в `/mnt/d/Projects/sysaudio-transcribe` (WSL) показывает только
  `README.md` (изменён) и `docs/uml.md` (новый, untracked) — и ничего больше; коммитов
  после `c4cc548` нет (`git log --oneline -1`).
- `python -m unittest` — 4/4 OK; `.py`-файлы, `run.cmd`, `prepare_model.py`, `config.json`
  по mtime не менялись.

## Заметки
- Локальные переменные — в `%TEMP%`/`/tmp` с уникальными именами; чужие файлы не трогать,
  ничего не удалять без нужды; временные файлы перечислить в отчёте.
- mermaid-cli/Chromium — только если уже доступны или легко ставятся; не тащить тяжёлые
  установки ради проверки, при отсутствии — mermaid.ink или статическая проверка.
- Формат: PASS/FAIL/BLOCKED по P1–P4 с доказательствами.
