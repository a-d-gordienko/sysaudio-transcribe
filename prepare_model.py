"""Проверяет модель из config.json и, если её нет локально, скачивает её с HuggingFace.

Запускается из run.cmd до окна: первый «Старт» не должен ждать скачивания.
"""

import json
import sys
from pathlib import Path

from faster_whisper.utils import _MODELS, download_model
from huggingface_hub import constants

CONFIG_PATH = Path(__file__).with_name("config.json")
MODEL_SIZES = {
    "tiny": "~75 МБ",
    "base": "~145 МБ",
    "small": "~464 МБ",
    "medium": "~1,5 ГБ",
    "large-v3": "~3 ГБ",
}


def read_model():
    """Имя модели из config.json; None, если файла нет, он битый или ключа нет."""
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["model"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def main():
    model = read_model()
    if not model:
        print(f'В {CONFIG_PATH} нет поля "model" или файл повреждён — исправьте config.json.',
              file=sys.stderr)
        return 1

    if Path(model).is_dir():
        print(f"Модель: локальная папка {Path(model).resolve()}")
        return 0

    repo_id = model if "/" in model else _MODELS.get(model)
    if repo_id is None:
        print(f"Неизвестная модель «{model}» в config.json. Допустимые: {', '.join(_MODELS)}",
              file=sys.stderr)
        return 1

    # любая ошибка здесь значит «в кэше нет» — дальше решает скачивание
    try:
        cached = download_model(model, local_files_only=True)
    except Exception:
        cached = None
    if cached:
        print(f"Модель «{model}» на месте: {cached}")
        return 0

    cache_dir = Path(constants.HF_HUB_CACHE) / f"models--{repo_id.replace('/', '--')}"
    size_note = f" ({MODEL_SIZES[model]})" if model in MODEL_SIZES else ""
    print(f"Модель «{model}» не найдена — качаю с https://huggingface.co/{repo_id}"
          f"{size_note} в {cache_dir}", flush=True)
    try:
        path = download_model(model)
    except Exception as exc:
        print(f"Не удалось скачать модель с https://huggingface.co/{repo_id}: {exc}\n"
              f"Проверьте интернет или скопируйте {cache_dir} с другого ПК.", file=sys.stderr)
        return 1
    print(f"Модель скачана: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
