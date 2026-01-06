import os
import shutil
import uuid
from pathlib import Path

from core.analyze_gp import analyze_gp


TMP_ROOT = "/tmp/gp_analyzer"


def create_job_workspace() -> Path:
    """
    Create an isolated workspace for a single analysis job.
    """
    job_id = str(uuid.uuid4())
    job_dir = Path(TMP_ROOT) / job_id
    job_dir.mkdir(parents=True, exist_ok=False)
    return job_dir


def run_analysis(uploaded_file_path: Path) -> dict:
    """
    Run GP analysis in an isolated workspace.

    Parameters
    ----------
    uploaded_file_path : Path
        Path to the uploaded .gp5 file (already saved by API layer)

    Returns
    -------
    dict
        Mapping from output type to file path:
        {
            "txt": Path,
            "xml": Path,
            "gp5": Path,
            "jianpu": Path
        }
    """
    job_dir = create_job_workspace()

    try:
        results = analyze_gp(
            input_gp=str(uploaded_file_path),
            output_dir=str(job_dir)
        )

        # Sanity check: ensure all expected outputs exist
        for key, path in results.items():
            if not os.path.exists(path):
                raise FileNotFoundError(f"Expected output missing: {path}")

        return {
            key: Path(path)
            for key, path in results.items()
        }

    except Exception as e:
        # If analysis fails, clean up workspace immediately
        shutil.rmtree(job_dir, ignore_errors=True)
        raise e
