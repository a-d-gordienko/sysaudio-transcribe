# UML-диаграммы sysaudio-transcribe

Диаграммы описывают текущий код проекта (`main.py`, `audio_capture.py`, `transcriber.py`,
`prepare_model.py`, `run.cmd`, `config.json`). Разметка — Mermaid, которая отображается на GitHub без плагинов.

## Компоненты и развёртывание

Схема показывает, что делает `run.cmd` при подготовке окружения и как устроен процесс `main.py`:
Tk-окно, потоки захвата и распознавания, внешние библиотеки и кэш модели. Модель скачивается один
раз в кэш HuggingFace, дальше приложение работает офлайн.

```mermaid
flowchart LR
    subgraph WINDOWS["Windows 10/11 x64"]
        subgraph PREP["Первый запуск: run.cmd"]
            RUN["run.cmd"]
            UV["uv<br/>%USERPROFILE%\\.local\\bin"]
            VENV[".venv<br/>Python 3.12"]
            REQ["requirements.txt"]
            PREP_PY["prepare_model.py"]
            HF_CACHE[("Кэш HuggingFace<br/>%USERPROFILE%\\.cache\\huggingface\\hub<br/>models--Systran--faster-whisper-&lt;model&gt;")]
        end

        CFG["config.json"]

        subgraph APP["Процесс main.py — окно Tkinter"]
            GUI["App<br/>Tk GUI: кнопки Старт/Стоп, статус, поле текста"]
            subgraph AUDIO["audio_capture.py"]
                LC["LoopbackCapture"]
                SEG["Segmenter"]
            end
            TR["transcriber.py<br/>Transcriber"]
        end

        subgraph SOUND["Захват звука"]
            SC["soundcard<br/>WASAPI loopback"]
            DEV["Устройство вывода<br/>по умолчанию"]
        end

        subgraph NATIVE["Распознавание"]
            FW["faster-whisper<br/>WhisperModel"]
            CT2["ctranslate2<br/>+ DLL nvidia-*"]
            GPU["GPU CUDA<br/>float16"]
            CPU["CPU<br/>int8, фолбэк"]
        end
    end

    HF["HuggingFace<br/>huggingface.co"]

    RUN -->|"проверяет и ставит"| UV
    UV -->|"uv venv -p 3.12"| VENV
    REQ -->|"uv pip install -r"| VENV
    RUN -->|"python prepare_model.py"| PREP_PY
    PREP_PY -->|"проверяет кэш"| HF_CACHE
    PREP_PY -->|"download_model()"| HF
    HF -->|"скачанная модель"| HF_CACHE
    CFG --> PREP_PY
    CFG --> GUI
    RUN -->|"python main.py"| GUI

    GUI -->|"поток _capture_loop"| LC
    GUI -->|"поток _recognize_loop"| TR
    LC --> SC
    SC --> DEV
    LC -->|"блоки 0.25 с, 16 кГц, float32"| SEG
    SEG -->|"queue.Queue — сегменты"| TR
    TR -->|"queue.Queue — события text, loaded, error"| GUI

    TR --> FW
    FW --> CT2
    CT2 -->|"cuBLAS и cuDNN из nvidia-*"| GPU
    CT2 -->|"если CUDA не поднялась"| CPU
    HF_CACHE -.->|"модель на диске"| FW
```

`config.json` читают и `prepare_model.py` (поле `model`), и `main.py` (`load_config()` с подстановкой
`DEFAULTS`). На GPU выбирается путь `cuda`/`float16`, при ошибке загрузки `Transcriber.load()`
переключается на `cpu`/`int8`; `add_cuda_dll_dirs()` подключает DLL `nvidia-*` из
`NVIDIA_PACKAGE_DIR`.

## Классы

Основные классы и их связи: `App` создаёт `Transcriber` в конструкторе, а `LoopbackCapture` и
`Segmenter` — на каждый запуск записи. Обмен идёт через `queue.Queue`, поэтому в полях у `App`
две очереди — `_segments` и `_events`.

```mermaid
classDiagram
    class App {
        -_root: Tk
        -_config: dict
        -_wav_path: Path
        -_events: Queue
        -_segments: Queue
        -_stop_event: Event
        -_running: bool
        -_model_ready: bool
        -_device: str
        -_note: str
        -_transcriber: Transcriber
        -_status: Label
        -_start_button: Button
        -_stop_button: Button
        -_text: ScrolledText
        +#95;#95;init#95;#95;(root, config, wav_path)
        +_build_ui()
        +_render_buttons()
        +_render_status()
        +_poll()
        +_start()
        +_stop()
        +_capture_loop(capture, segments, stop_event)
        +_recognize_loop(segments, stop_event)
        +_transcribe_file()
        +_file_worker()
        +_append_text(text)
        +_copy_all()
        +_save()
        +_clear()
    }

    class LoopbackCapture {
        -_sample_rate: int
        -_block_frames: int
        -_speaker: Speaker
        +device_name: str
        +#95;#95;init#95;#95;(sample_rate, block_sec)
        +blocks(stop_event)
    }

    class Segmenter {
        -_silence_rms: float
        -_max_samples: int
        -_pause_samples: int
        -_blocks: list
        -_samples: int
        -_silence_samples: int
        -_has_speech: bool
        +#95;#95;init#95;#95;(silence_rms, max_chunk_sec, sample_rate)
        +feed(block)
        +_cut()
    }

    class Transcriber {
        -model: str
        -device: str
        -compute_type: str
        -_engine: WhisperModel
        +#95;#95;init#95;#95;(model, device, compute_type)
        +load()
        +_create()
        +_warm_up()
        +transcribe(source)
    }

    class WhisperModel {
        <<faster-whisper>>
        +transcribe(audio, language, vad_filter)
    }

    App ..> LoopbackCapture : создаёт в _start()
    App ..> Segmenter : создаёт в _capture_loop()
    App *-- Transcriber : _transcriber
    Transcriber --> WhisperModel : _engine
```

`WhisperModel(model, device, compute_type)` — внешний класс `faster-whisper`; `Transcriber._warm_up()`
вызывает его `transcribe()` на 0.5 с нулей для проверки CUDA. `Segmenter.feed()` использует функцию
`rms(block)` из `audio_capture.py` (порог `silence_rms`, пауза `SILENCE_WINDOW_SEC = 0.4`,
принудительный рез `max_chunk_sec`); `LoopbackCapture` работает через `soundcard`
(`default_speaker()`, `get_microphone(..., include_loopback=True)`).

## Последовательности

### Рабочий цикл: «Старт» и «Стоп»

`App._start()` создаёт `LoopbackCapture`, две очереди и поток `_capture_loop` (захват и сегментация)
и поток `_recognize_loop` (загрузка модели и распознавание). Главный поток раз в 100 мс вызывает
`_poll()`, который читает события из `_events` и дописывает текст в поле; `_stop()` выставляет
`_stop_event` и кладёт `None` в очередь сегментов, чтобы разбудить поток распознавания.

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant App as App (главный поток, Tk)
    participant Cap as LoopbackCapture
    participant Seg as Segmenter
    participant CapLoop as поток _capture_loop
    participant RecLoop as поток _recognize_loop
    participant Tr as Transcriber
    participant WM as WhisperModel (faster-whisper)

    U->>App: клик «Старт» → _start()
    App->>Cap: LoopbackCapture()
    Cap-->>App: device_name
    note over App: _running = true, _device = device_name, _note = ""
    App->>CapLoop: Thread(_capture_loop, daemon=True)
    App->>RecLoop: Thread(_recognize_loop, daemon=True)
    App->>App: _render_status(), _render_buttons()<br/>«Старт» неактивна, «Стоп» активна

    par Захват звука
        CapLoop->>Seg: Segmenter(silence_rms, max_chunk_sec)
        loop пока не установлен stop_event
            CapLoop->>Cap: blocks(stop_event)
            Cap-->>CapLoop: блок 0.25 с, 16 кГц, float32
            CapLoop->>Seg: feed(block)
            Seg-->>CapLoop: готовые сегменты (пауза 0.4 с или max_chunk_sec)
            CapLoop->>CapLoop: segments.put(segment)
        end
    and Распознавание
        RecLoop->>Tr: load()
        Tr->>Tr: add_cuda_dll_dirs()
        Tr->>WM: WhisperModel(model, device, compute_type)
        Tr->>WM: _warm_up() — transcribe 0.5 с нулей
        alt CUDA и float16 поднялись
            Tr-->>RecLoop: ""
        else Сбой CUDA
            Tr->>Tr: device = cpu, compute_type = int8
            Tr->>WM: WhisperModel(model, cpu, int8), _warm_up()
            Tr-->>RecLoop: предупреждение о работе на CPU int8
        end
        alt load() выполнен
            RecLoop->>App: _events.put(("loaded", предупреждение))
            loop пока не установлен stop_event
                RecLoop->>RecLoop: segment = segments.get()
                RecLoop->>Tr: transcribe(segment)
                Tr->>WM: transcribe(segment, language=None, vad_filter=True)
                WM-->>Tr: segments
                Tr-->>RecLoop: text
                RecLoop->>App: _events.put(("text", text)) при непустом text
            end
        else load() бросил исключение
            RecLoop->>App: _events.put(("error", "модель не загрузилась: ..."))
        end
    and Опрос событий UI
        loop каждые 100 мс (root.after)
            App->>App: _poll()
            alt kind == "text"
                App->>App: _append_text(payload) — текст в поле
            else kind == "loaded"
                App->>App: _model_ready = true, _note = payload, _render_status()
            else kind == "error"
                App->>App: _stop(), _note = payload, _render_status()
            end
        end
    end

    U->>App: клик «Стоп» → _stop()
    App->>App: _running = false, _stop_event.set(), _segments.put(None)
    App->>App: _render_status(), _render_buttons()<br/>«Старт» активна, «Стоп» неактивна
    note over CapLoop,RecLoop: потоки видят stop_event и завершаются, набранный текст остаётся в поле
```

`_recognize_loop` также ловит исключение `transcribe()` и кладёт `("error", "распознавание: ...")`;
`_capture_loop` — `("error", "захват звука: ...")`. Любое событие `error` заставляет `_poll()`
вызвать `_stop()` и записать текст ошибки в `_note` (статус), после чего кнопки возвращаются в
исходное положение.

### Первый запуск `run.cmd`

`run.cmd` сначала проверяет `uv` (при отсутствии ставит через `https://astral.sh/uv/install.ps1`),
затем создаёт или пересоздаёт `.venv` с Python 3.12, ставит зависимости из `requirements.txt` и
запускает `prepare_model.py`. Тот читает `model` из `config.json`, проверяет локальную папку и кэш
HuggingFace, при необходимости качает модель; только после успеха запускается `main.py`.

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant Run as run.cmd
    participant UV as uv
    participant Venv as .venv (Python 3.12)
    participant Prep as prepare_model.py
    participant HF as HuggingFace Hub
    participant Cache as Кэш HF
    participant Main as main.py

    U->>Run: run.cmd (аргументы передаются в main.py)
    Run->>Run: chcp 65001, cd в папку проекта, PYTHONIOENCODING=utf-8
    Run->>UV: where uv
    alt uv не найден
        Run->>Run: добавить %USERPROFILE%/.local/bin и .cargo/bin в PATH, повторить where uv
        Run->>UV: powershell — установщик https://astral.sh/uv/install.ps1
        alt uv так и не появился
            Run-->>U: «Не удалось подготовить окружение.», pause, код 1
        end
    end

    alt .venv отсутствует или не на Python 3.12
        Run->>Venv: uv venv -p 3.12 .venv (битый — rmdir /s /q)
        alt не удалось создать
            Run-->>U: «Не удалось подготовить окружение.», pause, код 1
        end
    end

    Run->>Venv: python -c "import faster_whisper, soundcard, numpy"
    alt зависимости не установлены
        Run->>Venv: uv pip install --python .venv\Scripts\python.exe -r requirements.txt
        alt установка не удалась
            Run-->>U: «Не удалось подготовить окружение.», pause, код 1
        end
    end

    Run->>Prep: .venv\Scripts\python.exe prepare_model.py
    Prep->>Prep: read_model() из config.json
    alt config.json без поля model или повреждён
        Prep-->>Run: stderr, код 1
        Run-->>U: «Не удалось подготовить окружение.», pause, код 1
    else model — локальная папка
        Prep-->>Run: «Модель: локальная папка ...», код 0
    else неизвестная модель
        Prep-->>Run: stderr со списком допустимых, код 1
        Run-->>U: «Не удалось подготовить окружение.», pause, код 1
    else модель есть в кэше
        Prep->>Cache: download_model(model, local_files_only=True)
        Cache-->>Prep: путь
        Prep-->>Run: «Модель model на месте: путь», код 0
    else модели нет в кэше
        Prep->>Cache: download_model(model)
        Cache->>HF: скачать модель по репозиторию
        alt скачано
            HF-->>Cache: файлы модели
            Cache-->>Prep: путь
            Prep-->>Run: «Модель скачана: путь», код 0
        else ошибка сети или HuggingFace
            Prep-->>Run: stderr с URL и папкой кэша, код 1
            Run-->>U: «Не удалось подготовить окружение.», pause, код 1
        end
    end

    Run->>Main: .venv\Scripts\python.exe main.py %*
    Main->>Main: load_config(), App(root, config, args.file), root.mainloop()
    Main-->>U: окно приложения
```

При ошибке на любом шаге `run.cmd` переходит на метку `:error`: печатает «Не удалось подготовить
окружение.», делает `pause` и завершается с кодом 1, окно не открывается. Если модель уже в кэше,
`prepare_model.py` возвращает 0 без скачивания, и `main.py` стартует сразу.

## Состояния

Диаграмма состояний показывает, как меняются статус и кнопки «Старт»/«Стоп». В «остановлено»
активна только «Старт», в «слушаю» — только «Стоп»; ошибки захвата и распознавания возвращают
приложение в «остановлено», а режим `--file` распознаёт файл без слушания.

```mermaid
stateDiagram-v2
    state "Остановлено" as Stopped
    state "Слушаю" as Listening
    state "Режим --file" as FileMode

    [*] --> Stopped : main.py без --file<br/>_running = false
    [*] --> FileMode : main.py --file путь

    Stopped --> Stopped : клик «Старт» — ошибка LoopbackCapture()<br/>_note = «захват звука: ...», кнопки без изменений
    Stopped --> Listening : клик «Старт» — _start()<br/>_running = true, потоки _capture_loop и _recognize_loop

    Listening --> Stopped : клик «Стоп» — _stop()
    Listening --> Stopped : событие "error" в _poll() — _stop()<br/>ошибка модели, распознавания или захвата
    Listening --> Listening : "loaded" — _model_ready = true<br/>_note = предупреждение или ""
    Listening --> Listening : "text" — _append_text(text) в поле
    Listening --> Listening : _stop() при _running = false — ничего не делает

    FileMode --> FileMode : _note = «файл: имя»<br/>_file_worker загружает модель и распознаёт файл
    FileMode --> Stopped : "text" — _append_text(text) в поле
    FileMode --> Stopped : "error" — _note = ошибка распознавания файла
    FileMode --> Listening : клик «Старт» — _start()

    note right of Stopped
        Статус: модель, движок, «остановлено».
        До первой загрузки движок — «модель не загружена».
        «Старт» активна, «Стоп» неактивна.
        Повторный «Старт» дописывает в тот же текст.
    end note

    note right of Listening
        В статусе «слушаю», «Старт» неактивна, «Стоп» активна.
        В потоке _recognize_loop идёт загрузка модели: CUDA/float16,
        при сбое — CPU int8 с предупреждением в _note.
    end note
```

В режиме `--file` (`App(root, config, wav_path)`) `_transcribe_file()` выставляет
`_note = "файл: имя"` и запускает `_file_worker()`, который кладёт в `_events` события `loaded`,
`text` и `error`; результат печатается в поле и в stdout. Если загрузка модели не удалась даже
на CPU, исключение из `Transcriber.load()` превращается в событие `error`, и приложение остаётся
в «остановлено» с текстом ошибки в статусе.
