# etl_app/plugins/transform_to_canonical.py
import os
import json

# Определяем путь к хранилищу
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_PATH = os.path.join(PLUGIN_DIR, '..', 'storage', 'data.json')
VAT_RATE = 0.20 # НДС 20%

def run(inputs):
    """
    Transforms data from the 'staging' layer to the 'canonical' layer.
    It renames columns and calculates a new field 'cost_total_vat'.

    DELIBERATE BUG: The 'cost_smr_total' is miscalculated by adding 1000
    to each record to simulate a transformation error.
    """
    # Read data from storage
    with open(STORAGE_PATH, 'r', encoding='utf-8') as f:
        storage_data = json.load(f)

    staging_records = storage_data.get('staging', [])
    if not staging_records:
        return {"status": "success", "message": "No staging data to transform."}

    canonical_records = []
    for record in staging_records:
        # DELIBERATE BUG HERE!
        # This should just be record['cost_smr'], but we add an error.
        cost_smr_total_buggy = record.get('cost_smr', 0) + 1000

        cost_total_vat = cost_smr_total_buggy * (1 + VAT_RATE)

        canonical_record = {
            "id": record.get('position_code'),
            "period": record.get('period'),
            "task_name": record.get('task_description'),
            "cost_smr_total": cost_smr_total_buggy,
            "cost_total_vat": round(cost_total_vat, 2)
        }
        canonical_records.append(canonical_record)

    # Update canonical data in storage
    storage_data['canonical'] = canonical_records

    # Write back to storage
    with open(STORAGE_PATH, 'w', encoding='utf-8') as f:
        json.dump(storage_data, f, indent=4)

    return {
        "status": "success",
        "message": f"{len(canonical_records)} records transformed to canonical.",
        "records_transformed": len(canonical_records)
    }
