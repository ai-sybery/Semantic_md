# etl_app/plugins/validate_metrics.py
import os
import json

# Определяем путь к хранилищу
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_PATH = os.path.join(PLUGIN_DIR, '..', 'storage', 'data.json')

def get_actual_metrics(records, data_layer):
    """Helper function to calculate metrics from a list of records."""
    if not records:
        return {
            "record_count": 0,
            "total_sum_cost_total": 0.0,
        }

    metrics = {"record_count": len(records)}

    if data_layer == 'staging':
        # In staging, 'cost_total' is calculated from quantity and unit_price
        total_sum = sum(rec.get('quantity', 0) * rec.get('unit_price', 0) for rec in records)
        metrics["total_sum_cost_total"] = round(total_sum, 2)

    elif data_layer == 'canonical':
        # In canonical, we sum 'cost_smr_total' and check for columns
        total_sum = sum(rec.get('cost_smr_total', 0) for rec in records)
        metrics["total_sum_cost_total"] = round(total_sum, 2)
        if records:
            metrics["columns_exist"] = list(records[0].keys())

    return metrics


def run(inputs):
    """
    Validates metrics for a specific data layer ('staging' or 'canonical')
    against expected values.
    """
    data_layer = inputs.get('data_layer')
    expected_metrics = inputs.get('expected_metrics', {})

    if not data_layer:
        raise ValueError("Input 'data_layer' is required.")

    # Read data from storage
    with open(STORAGE_PATH, 'r', encoding='utf-8') as f:
        storage_data = json.load(f)

    records = storage_data.get(data_layer, [])
    actual_metrics = get_actual_metrics(records, data_layer)

    # Compare metrics
    validation_passed = True
    comparison_details = {}

    for key, expected_value in expected_metrics.items():
        actual_value = actual_metrics.get(key)

        # Special check for columns_exist
        if key == "columns_exist":
            is_subset = set(expected_value).issubset(set(actual_value or []))
            match = is_subset
        else:
            match = (actual_value == expected_value)

        comparison_details[key] = {
            "actual": actual_value,
            "expected": expected_value,
            "match": match
        }
        if not match:
            validation_passed = False

    return {
        "status": "success",
        "validation_passed": validation_passed,
        "details": comparison_details
    }
