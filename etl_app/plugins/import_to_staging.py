# etl_app/plugins/import_to_staging.py
import os
import json
import pandas as pd

# Определяем путь к хранилищу относительно текущего файла
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_PATH = os.path.join(PLUGIN_DIR, '..', 'storage', 'data.json')
# Определяем базовый путь для данных относительно PROJECT_ROOT, который является etl_app
PROJECT_ROOT = os.path.join(PLUGIN_DIR, '..')

def run(inputs):
    """
    Loads data from a CSV file and writes it to the 'staging' layer in storage.
    """
    csv_relative_path = inputs.get('csv_file_path')
    if not csv_relative_path:
        raise ValueError("Input 'csv_file_path' is required.")

    csv_full_path = os.path.join(PROJECT_ROOT, csv_relative_path)

    if not os.path.exists(csv_full_path):
        raise FileNotFoundError(f"CSV file not found at: {csv_full_path}")

    # Read data from storage
    with open(STORAGE_PATH, 'r', encoding='utf-8') as f:
        storage_data = json.load(f)

    # Read CSV and convert to records
    df = pd.read_csv(csv_full_path)
    staging_records = df.to_dict(orient='records')

    # Update staging data
    storage_data['staging'] = staging_records

    # Write back to storage
    with open(STORAGE_PATH, 'w', encoding='utf-8') as f:
        json.dump(storage_data, f, indent=4)

    return {
        "status": "success",
        "message": f"{len(staging_records)} records imported to staging.",
        "records_imported": len(staging_records)
    }
