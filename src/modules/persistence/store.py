"""Save evaluation results to JSON files."""

import json
import os
from datetime import datetime, timezone

from src.common.config import project_root


def save_result(result, output_dir=None):
    """Save final evaluation result to a timestamped JSON file.

    Args:
        result: The final evaluation result dict.
        output_dir: Optional output directory. Defaults to <project_root>/output.

    Returns:
        Path to the saved file.
    """
    if output_dir is None:
        output_dir = os.path.join(project_root(), "output")

    os.makedirs(output_dir, exist_ok=True)

    job_id = result.get("job_id", "unknown")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"evaluation_{job_id}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w") as f:
        json.dump(result, f, indent=2)

    return filepath


def save_intermediate(data, stage_name, job_id, output_dir=None):
    """Save intermediate pipeline stage output for debugging.

    Args:
        data: The intermediate result dict.
        stage_name: Name of the pipeline stage (e.g. 'marks_validation').
        job_id: The job ID.
        output_dir: Optional output directory.

    Returns:
        Path to the saved file.
    """
    if output_dir is None:
        output_dir = os.path.join(project_root(), "output", "intermediate")

    os.makedirs(output_dir, exist_ok=True)

    filename = f"{stage_name}_{job_id}.json"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

    return filepath
