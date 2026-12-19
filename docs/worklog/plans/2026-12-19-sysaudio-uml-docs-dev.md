# Задание разработчику: UML-диаграммы в документации (Mermaid)

Адресат: developer
Проект: `D:\Projects\sysaudio-transcribe` (git-репозиторий, ветка `main`; коммитов/пушей НЕ делать)
Дата: 2026-12-19
Дизайн: `docs/2026-12-11-system-audio-transcribe-design.md`

## Цель
Добавить в документацию UML-диаграммы четырёх типов на Mermaid: отдельный файл
`docs/uml.md` (русский язык) + ссылка на него из `README.md`. Содержимое должно точно
соответствовать текущему коду (`main.py` с `_render_buttons`, `audio_capture.py`,
`transcriber.py`, `prepare_model.py`, `run.cmd`, `config.json`).

## Точный скоуп
Создать `docs/uml.md` со вступлением (1–2 строки) и разделами, в каждом — блок
```` ```mermaid ```` и 1–3 предложения пояснения текстом:

1. **Диаграмма компонентов/развёртывания** (`flowchart LR` + `subgraph`):
   - `run.cmd` → `uv` / `.venv` (Python 3.12) → `prepare_model.py` → кэш HuggingFace
     (`%USERPROFILE%\.cache\huggingface\hub\models--Systran--faster-whisper-<model>`);
   - `main.py` (`App`: Tk GUI, кнопки, статус, поле текста), `audio_capture.py`
     (`LoopbackCapture` → WASAPI loopback `soundcard` → `Segmenter`),
     `transcriber.py` (`Transcriber` → `faster-whisper` → `ctranslate2` + DLL `nvidia-*` →
     GPU CUDA float16 / CPU int8), `config.json`.
2. **Диаграмма классов** (`classDiagram`): `App`, `LoopbackCapture`, `Segmenter`,
   `Transcriber` — ключевые поля и методы (имена как в коде), связи; внешние
   `WhisperModel` (faster-whisper) при необходимости.
3. **Диаграммы последовательности** (`sequenceDiagram`), две:
   - «Рабочий цикл»: клик «Старт» → `App._start` → `LoopbackCapture`/потоки
     `_capture_loop`/`_recognize_loop` → `Segmenter.feed` → очередь → `Transcriber.load`
     (прогрев, при сбое CUDA — CPU int8) → `transcribe` → `_events` → `_poll` → текст в
     поле; «Стоп» → остановка, кнопки возвращаются.
   - «Первый запуск `run.cmd`»: uv (проверка/установка) → `.venv` → зависимости →
     `prepare_model.py` (модель на месте / скачать с HuggingFace / ошибка) → `main.py`.
4. **Диаграмма состояний** (`stateDiagram-v2`): состояния приложения/кнопок
   «остановлено» (Старт активна, Стоп неактивна) ↔ «слушаю» (Старт неактивна, Стоп
   активна), включая ветки: отказ захвата звука (остаётся «остановлено»), ошибка
   распознавания → останов, режим `--file` (старт без слушания). При желании — пометка
   про загрузку модели/фолбэк CPU.
- В `README.md` — короткий раздел «Документация» (или строку в существующем) со ссылкой
  `[UML-диаграммы](docs/uml.md)`; больше README не трогать.

## Требования к Mermaid-разметке
- Только стандартный синтаксис Mermaid, который рендерит GitHub (без плагинов).
- Подписи с пробелами/кириллицей/спецсимволами — в кавычках: `A["Текст (пояснение)"]`;
  в `sequenceDiagram` не использовать `;` внутри сообщений; `subgraph` закрывать `end`.
- Никаких внешних картинок и PlantUML — только текст в markdown.
- Сверять факты с кодом: имена классов/методов/полей, порядок шагов, отсутствие
  несуществующих функций.

## НЕ делать
- Не менять код (`*.py`), `run.cmd`, `prepare_model.py`, `config.json`,
  `requirements.txt`, `tests/`, `LICENSE`, `.gitignore`, прочие `docs/*` (кроме нового
  `docs/uml.md`). Ничего не коммитить и не пушить (репозиторий на GitHub уже есть —
  публикация отдельной командой пользователя). Не удалять файлы.

## Входные данные
- `main.py`, `audio_capture.py`, `transcriber.py`, `prepare_model.py`, `run.cmd`,
  `config.json`, `README.md`, `docs/2026-12-11-system-audio-transcribe-design.md`.

## Ожидаемый результат
- Новый `docs/uml.md`, правка `README.md` (ссылка), отчёт: какие диаграммы, как
  проверен синтаксис (например, рендер через mermaid.ink/локальный mmdc, если доступно,
  или статическая проверка + её вывод), статус DONE | PARTIAL | BLOCKED.

## Критерии готовности
- `docs/uml.md` содержит 4 типа диаграмм (flowchart, classDiagram, sequenceDiagram ×2,
  stateDiagram-v2), все блоки `mermaid` закрыты; ссылка из README рабочая.
- Содержимое соответствует коду (проверется тестером).
- `git status` показывает только `docs/uml.md` (новый) и `README.md` (изменён).
