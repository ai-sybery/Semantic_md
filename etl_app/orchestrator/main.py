
import os
import json
import importlib.util
import xml.etree.ElementTree as ET
import argparse
import sys
from datetime import datetime

# --- Constants ---
# Определяем абсолютные пути относительно этого файла, чтобы избежать проблем с CWD
# Get the absolute path of the directory containing the current script
ORCHESTRATOR_DIR = os.path.dirname(os.path.abspath(__file__))
# Navigate up to the project root (etl_app)
PROJECT_ROOT = os.path.dirname(ORCHESTRATOR_DIR)

# Set python path to include the project root, so we can import plugins
sys.path.insert(0, PROJECT_ROOT)

RAG_GUIDES_PATH = os.path.join(PROJECT_ROOT, 'rag_guides')
PLUGINS_PATH = os.path.join(PROJECT_ROOT, 'plugins')
STORAGE_PATH = os.path.join(PROJECT_ROOT, 'storage', 'data.json')
LOGS_PATH = os.path.join(PROJECT_ROOT, 'logs')

# --- Utility Functions ---

def find_guide_for_goal(goal):
    """
    Finds the most relevant RAG guide for a given goal.
    (Simple keyword matching for now)
    """
    # Simple logic: "validate" goal maps to "etl_validation_guide.xml"
    if "validate" in goal.lower():
        return os.path.join(RAG_GUIDES_PATH, 'etl_validation_guide.xml')
    return None

def execute_plugin(plugin_name, inputs):
    """
    Dynamically loads and executes a plugin function with given inputs.
    """
    plugin_path = os.path.join(PLUGINS_PATH, f"{plugin_name}.py")
    if not os.path.exists(plugin_path):
        raise FileNotFoundError(f"Plugin file not found: {plugin_path}")

    # Dynamically import the module
    spec = importlib.util.spec_from_file_location(plugin_name, plugin_path)
    plugin_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin_module)

    # Convention: the main function in a plugin is named 'run'
    if hasattr(plugin_module, 'run'):
        print(f"    - Executing plugin '{plugin_name}' with inputs: {inputs}")
        result = plugin_module.run(inputs)
        return result
    else:
        raise AttributeError(f"Plugin '{plugin_name}' does not have a 'run' function.")

# --- Main Orchestrator Logic ---

def main(goal):
    """
    Main orchestrator function.
    """
    start_time = datetime.now()
    print(f"Orchestrator started at {start_time.isoformat()} for goal: '{goal}'")

    # 1. Find the right guide
    guide_path = find_guide_for_goal(goal)
    if not guide_path:
        print(f"Error: Could not find a RAG guide for the goal: '{goal}'")
        return

    print(f"\n[Phase 1/3] Planning: Using RAG guide '{os.path.basename(guide_path)}'")

    # 2. Parse the guide
    try:
        tree = ET.parse(guide_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"Error: Failed to parse XML guide '{guide_path}'. Details: {e}")
        return

    plan = root.find('plan')
    if plan is None:
        print("Error: XML guide does not contain a <plan> tag.")
        return

    steps = plan.findall('step')
    print(f"  - Plan consists of {len(steps)} steps.")

    # 3. Execute the plan step-by-step
    print("\n[Phase 2/3] Execution: Running plugins...")
    results = []
    execution_successful = True
    for i, step in enumerate(steps, 1):
        step_name = step.get('name', f"Unnamed Step {i}")
        plugin_name = step.find('plugin_name').text.strip()
        inputs_raw = step.find('inputs').text.strip()

        try:
            inputs = json.loads(inputs_raw)
            print(f"\n  Executing Step {i}: '{step_name}'")
            result = execute_plugin(plugin_name, inputs)

            # --- PCAM Logic: Check validation results ---
            # If the plugin is a validator, check its specific output
            if plugin_name == 'validate_metrics':
                if not result.get('validation_passed', True):
                    execution_successful = False # Mark the whole process as failed
                    print(f"    - VALIDATION FAILED at step '{step_name}'.")

            results.append({
                "step": step_name,
                "plugin": plugin_name,
                "status": "SUCCESS",
                "output": result
            })
            print(f"    - Step '{step_name}' completed successfully.")

        except Exception as e:
            print(f"    - ERROR at Step '{step_name}': {e}")
            results.append({
                "step": step_name,
                "plugin": plugin_name,
                "status": "FAILURE",
                "error_message": str(e)
            })
            execution_successful = False
            break # Stop execution on first exception

    # 4. Generate Report
    end_time = datetime.now()
    final_status = "SUCCESS" if execution_successful else "FAILURE"
    duration = end_time - start_time

    # --- Console Reporting ---
    print("\n[Phase 3/3] Reporting: Execution finished.")
    print("-------------------------------------------")
    print("           EXECUTION SUMMARY")
    print("-------------------------------------------")
    for res in results:
        print(f"  Step: {res['step']} ({res['plugin']})")
        print(f"  Status: {res['status']}")
        if res['status'] == 'SUCCESS':
            # Special formatting for validation reports
            if res['plugin'] == 'validate_metrics':
                if res['output'].get('validation_passed'):
                    print("  - Validation: PASSED")
                else:
                    print("  - Validation: FAILED")
                print(f"  - Details: {json.dumps(res['output']['details'], indent=4)}")
            else:
                 print(f"  Output: {json.dumps(res['output'], indent=4)}")
        else:
            print(f"  Error: {res['error_message']}")
        print("  ---")
    print(f"\nOverall Status: {final_status}")
    print(f"Total execution time: {duration}")
    print("-------------------------------------------")

    # --- Markdown File Reporting ---
    report_filename = f"etl_report_{start_time.strftime('%Y%m%d_%H%M%S')}.md"
    report_path = os.path.join(LOGS_PATH, report_filename)
    generate_markdown_report(report_path, goal, final_status, duration, results)
    print(f"Markdown report saved to: {report_path}")

    # Exit with a non-zero code if the process failed
    if not execution_successful:
        sys.exit(1)

def generate_markdown_report(filepath, goal, final_status, duration, results):
    """Generates a Markdown report of the execution."""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# ETL Validation Report\n\n")
        f.write(f"**Goal**: `{goal}`\n\n")
        f.write(f"**Final Status**: **{final_status}**\n\n")
        f.write(f"**Total Duration**: `{duration}`\n\n")
        f.write(f"---\n\n")

        for i, res in enumerate(results, 1):
            f.write(f"## Step {i}: {res['step']}\n\n")
            f.write(f"- **Plugin**: `{res['plugin']}`\n")
            f.write(f"- **Status**: `{res['status']}`\n")

            if res['status'] == 'SUCCESS':
                output = res['output']
                f.write(f"### Output\n")
                if res['plugin'] == 'validate_metrics':
                    validation_status = "PASSED" if output.get('validation_passed') else "FAILED"
                    f.write(f"\n**Validation Result: {validation_status}**\n")
                    f.write("```json\n")
                    f.write(json.dumps(output.get('details', {}), indent=2))
                    f.write("\n```\n")
                else:
                    f.write("```json\n")
                    f.write(json.dumps(output, indent=2))
                    f.write("\n```\n")
            else:
                f.write(f"### Error\n")
                f.write(f"```\n{res['error_message']}\n```\n")

            f.write(f"---\n\n")

if __name__ == "__main__":
    # Setup argument parser
    parser = argparse.ArgumentParser(description="PCAM ETL Orchestrator")
    parser.add_argument("goal", type=str, help="The user's goal, e.g., 'validate smeta'.")

    args = parser.parse_args()

    # Create logs directory if it doesn't exist
    os.makedirs(LOGS_PATH, exist_ok=True)

    main(args.goal)
