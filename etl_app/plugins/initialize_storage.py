# etl_app/plugins/initialize_storage.py
import os
import json

# Определяем путь к хранилищу относительно текущего файла
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_PATH = os.path.join(PLUGIN_DIR, '..', 'storage', 'data.json')

def run(inputs):
    """
    Initializes or clears the storage file.
    It creates a JSON file with 'staging' and 'canonical' keys.
    """
    os.makedirs(os.path.dirname(STORAGE_PATH), exist_ok=True)

    initial_data = {
        "staging": [],
        "canonical": []
    }

    with open(STORAGE_PATH, 'w', encoding='utf-8') as f:
        json.dump(initial_data, f, indent=4)

    return {"status": "success", "message": f"Storage initialized at {STORAGE_PATH}"}
