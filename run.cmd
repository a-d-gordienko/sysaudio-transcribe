@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem --- вывод python тоже в UTF-8: на чужом ПК консоль может быть cp1251/cp866 ---
set "PYTHONIOENCODING=utf-8"
set "PY=.venv\Scripts\python.exe"

rem --- uv: PATH, стандартные папки установки, иначе ставим сами ---
where uv >nul 2>nul
if errorlevel 1 set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
where uv >nul 2>nul
if errorlevel 1 (
  echo uv не найден — ставлю с https://astral.sh/uv/install.ps1 в %USERPROFILE%\.local\bin
  powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
  if errorlevel 1 goto :error
  set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
)
where uv >nul 2>nul
if errorlevel 1 (
  echo uv так и не появился. Поставьте вручную: https://docs.astral.sh/uv/
  goto :error
)

rem --- .venv: должен быть живым и на Python 3.12; скопированный с другого ПК здесь и падает ---
if exist "%PY%" "%PY%" -c "import sys; sys.exit(int(sys.version_info.major!=3 or sys.version_info.minor!=12))" >nul 2>nul
if exist "%PY%" if errorlevel 1 (
  echo .venv битый или перенесённый с другого ПК — пересоздаю
  rmdir /s /q ".venv"
  if exist "%PY%" (
    echo Не удалось удалить .venv — закройте программы, которые его используют, и повторите.
    goto :error
  )
)

if not exist "%PY%" (
  echo Python 3.12/.venv не найден — создаю в %CD%\.venv
  uv venv -p 3.12 .venv || goto :error
)

rem --- зависимости: ставим только если их нет ---
"%PY%" -c "import faster_whisper, soundcard, numpy" >nul 2>nul
if errorlevel 1 (
  echo Зависимости не установлены — ставлю из PyPI по requirements.txt ~2,2 ГБ в %CD%\.venv
  uv pip install --python "%PY%" -r requirements.txt || goto :error
)

rem --- модель: проверка и скачивание до окна, чтобы первый «Старт» не ждал ---
"%PY%" prepare_model.py || goto :error

echo Запускаю...
"%PY%" main.py %*
goto :eof

:error
echo Не удалось подготовить окружение.
pause
endlocal
exit /b 1
