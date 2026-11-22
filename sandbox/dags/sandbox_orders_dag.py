"""Synthetic Airflow DAG definition for local Milestone 3 validation (no Airflow runtime required)."""

from __future__ import annotations

DAG_CONFIG = {
    "dag_id": "sandbox_orders_medallion_daily",
    "schedule": "@daily",
    "catchup": False,
    "tags": ["cg-harness", "sandbox", "medallion"],
    "tasks": [
        {"task_id": "extract_raw_gcs", "depends_on": []},
        {"task_id": "transform_silver_orders", "depends_on": ["extract_raw_gcs"]},
        {"task_id": "transform_gold_summary", "depends_on": ["transform_silver_orders"]},
        {"task_id": "run_behavioural_evals", "depends_on": ["transform_gold_summary"]},
    ],
}


def validate_dag_structure(config: dict = DAG_CONFIG) -> bool:
    task_ids = {t["task_id"] for t in config["tasks"]}
    for task in config["tasks"]:
        for dep in task["depends_on"]:
            if dep not in task_ids:
                raise ValueError(f"Unknown dependency '{dep}' in task '{task['task_id']}'")
    return True


if __name__ == "__main__":
    assert validate_dag_structure()
    print(f"DAG '{DAG_CONFIG['dag_id']}' validated locally ({len(DAG_CONFIG['tasks'])} tasks).")
