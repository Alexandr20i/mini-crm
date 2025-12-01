import uvicorn
import sys
import os
import platform


def set_encoding():
    """Устанавливаем правильную кодировку для консоли"""
    system = platform.system()

    if system == "Windows":
        # Для Windows
        os.system('chcp 65001 > nul')
        # Альтернативный способ для Windows
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    elif system in ["Darwin", "Linux"]:
        # Для macOS и Linux обычно UTF-8 уже установлен
        # Но мы явно устанавливаем кодировку
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')

    # Устанавливаем кодировку по умолчанию
    if sys.version_info >= (3, 7):
        sys.stdout.reconfigure(errors='replace' if hasattr(sys.stdout, 'reconfigure') else None)

    print(f"Система: {system}")
    print(f"Кодировка stdout: {sys.stdout.encoding}")
    print(f"Кодировка stderr: {sys.stderr.encoding}")


if __name__ == "__main__":
    # Устанавливаем кодировку
    set_encoding()

    # Конфигурация для uvicorn
    config = {
        "app": "app.main:app",
        "host": "0.0.0.0",
        "port": 8000,
        "reload": True,
        "log_level": "info",
    }

    # Дополнительные настройки для разных ОС
    system = platform.system()
    if system == "Windows":
        config["loop"] = "asyncio"  # Для Windows лучше использовать asyncio
    elif system == "Darwin":
        config["workers"] = 1  # Для macOS

    print(f"\nЗапуск сервера на http://{config['host']}:{config['port']}")
    print(f"Документация: http://{config['host']}:{config['port']}/docs")
    print("Для остановки нажмите Ctrl+C\n")

    uvicorn.run(**config)