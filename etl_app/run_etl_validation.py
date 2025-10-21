
# /etl_app/run_etl_validation.py

import subprocess
import sys
import os

def main():
    """
    Главная точка входа для запуска процесса валидации ETL.
    Определяет цель и вызывает оркестратор.
    """
    # Определяем стратегическую цель
    goal = "validate smeta gge"

    print(f"--- Starting ETL Validation Process ---")
    print(f"Strategic Goal: '{goal}'")
    print("-" * 35)

    # Получаем путь к скрипту оркестратора
    # Скрипт находится в той же директории, что и 'orchestrator'
    current_dir = os.path.dirname(os.path.abspath(__file__))
    orchestrator_script_path = os.path.join(current_dir, 'orchestrator', 'main.py')

    # Проверяем, существует ли скрипт оркестратора
    if not os.path.exists(orchestrator_script_path):
        print(f"Error: Orchestrator script not found at '{orchestrator_script_path}'")
        sys.exit(1)

    # Формируем команду для запуска оркестратора
    command = [sys.executable, orchestrator_script_path, goal]

    try:
        # Запускаем оркестратор как дочерний процесс
        # Используем check=True, чтобы выбросить исключение, если процесс вернет ненулевой код
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8'
        )

        # Печатаем стандартный вывод оркестратора
        print("\n--- Orchestrator Output ---")
        print(process.stdout)
        print("--- End of Orchestrator Output ---\n")
        print("ETL Validation Process finished successfully.")

    except subprocess.CalledProcessError as e:
        # Если оркестратор завершился с ошибкой, печатаем и stdout, и stderr
        print("\n--- Orchestrator Output (on error) ---")
        print(e.stdout)
        print("--- End of Orchestrator Output ---\n")

        print("\n--- Orchestrator ERROR ---")
        print(e.stderr)
        print("--- End of Orchestrator ERROR ---\n")

        print("ETL Validation Process failed.")
        # No need for sys.exit(1) here as the script will terminate anyway
    except FileNotFoundError:
        print(f"Error: Python interpreter '{sys.executable}' not found.")
        sys.exit(1)


if __name__ == "__main__":
    main()
