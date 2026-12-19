# Задание devops: опубликовать проект на GitHub (a-d-gordienko/sysaudio-transcribe)

Адресат: devops
Проект: `D:\Projects\sysaudio-transcribe` (в WSL: `/mnt/d/Projects/sysaudio-transcribe`)
Дата: 2026-12-19

## Цель
Опубликовать исходники `sysaudio-transcribe` в **новом** публичном репозитории
`a-d-gordienko/sysaudio-transcribe` (лицензия MIT уже подготовлена ведущим: `LICENSE`,
раздел в `README.md`, `.gitignore`).

## Входные данные (проверено ведущим)
- WSL: Ubuntu 2, `gh 2.98.0` в `/home/gor/.local/bin/gh`, залогинен `a-d-gordienko`, scopes
  `gist, read:org, repo`; `git 2.43.0`.
- В WSL `git config --global user.name/user.email` пусты. Репозитория
  `a-d-gordienko/sysaudio-transcribe` ещё нет.
- В папке проекта уже лежат: `.gitignore` (`.venv/`, `__pycache__/`, `*.pyc`), `LICENSE`
  (MIT, Copyright (c) 2026 Alexandr Gordienko), `README.md` (есть раздел «Лицензия»),
  исходники, `tests/`, `docs/`.
- Каталоги `.venv/` и `__pycache__/` в репозиторий НЕ идут.

## Точный скоуп (команды в WSL, bash)
1. В `/mnt/d/Projects/sysaudio-transcribe`:
   - задать локальные (не глобальные!) данные автора:
     `git config user.name "Alexandr Gordienko"`,
     `git config user.email "33321932+a-d-gordienko@users.noreply.github.com"`;
   - `git init -b main`;
   - добавить явными путями (не `git add -A`):
     `.gitignore LICENSE README.md requirements.txt run.cmd config.json main.py transcriber.py
     audio_capture.py prepare_model.py tests docs`;
   - проверить `git status --short`: в индексе нет `.venv/`, `__pycache__/`, `*.pyc`, ничего
     лишнего;
   - `git commit -m "Initial commit: sysaudio-transcribe v1 (MIT)"`.
2. Создать публичный репозиторий и запушить:
   `gh repo create a-d-gordienko/sysaudio-transcribe --public --source=. --remote=origin --push --description "Windows-приложение: локальная транскрибация системного звука (faster-whisper + WASAPI loopback)"`.
   Если репозиторий уже существует — не пересоздавать, сообщить и остановиться.
3. Проверить и приложить вывод:
   - `gh repo view a-d-gordienko/sysaudio-transcribe --json name,visibility,url,defaultBranchRef,licenseInfo`;
   - `git ls-remote origin` и `git log --oneline -1`;
   - полный список файлов в ветке `main` через
     `gh api repos/a-d-gordienko/sysaudio-transcribe/git/trees/main?recursive=1 --jq '.tree[].path'`
     — убедиться: есть `LICENSE`, `README.md`, `run.cmd`, `prepare_model.py`, `docs/...`;
     нет `.venv`, `__pycache__`, `*.pyc`;
   - `git status --short` — чисто (неотслеживаемых нет, игнорируемые не показываются);
   - `git show HEAD:run.cmd | file -` или проверка байтов — переводы строк в `run.cmd`
     по-прежнему CRLF (в рабочей копии и в коммите); `run.cmd` не менялся.
4. НЕ создавать PR (пушим прямо в `main` в новый пустой репозиторий), не добавлять
   лицензию/README через GitHub API, не трогать `.venv`, не удалять файлы, не делать
   `git clean`/`git reset`, не менять глобальный git config.

## НЕ делать
- Ничего сверх перечисленного: не настраивать CI/Actions, topics, pages, релизы; не править
  содержимое файлов проекта (кроме локального git config в этом репозитории).

## Ожидаемый результат
- Репозиторий `https://github.com/a-d-gordienko/sysaudio-transcribe` создан, публичный,
  ветка `main`, один коммит, файлы выше; в репозитории есть `LICENSE` (MIT) и раздел
  «Лицензия» в README.

## Критерии готовности
- Вывод `gh repo view` показывает `PUBLIC`, `defaultBranchRef.name == "main"`, `MIT License`.
- В дереве `main` нет `.venv`/`__pycache__`/`*.pyc`.
- `git status --short` пуст; рабочая копия на `D:` не пострадала.
- Статус: DONE | PARTIAL | BLOCKED, с выводами команд текстом.
