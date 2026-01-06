import shutil
from pathlib import Path
import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

from .workers import run_analysis, TMP_ROOT


router = APIRouter()


@router.post("/analyze")
async def analyze_gp_api(file: UploadFile = File(...)):
    """
    Upload a .gp5 file, run analysis, and return download URLs.
    """
    if not file.filename.lower().endswith(".gp5"):
        raise HTTPException(status_code=400, detail="Only .gp5 files are supported")

    job_id = str(uuid.uuid4())
    job_dir = Path(TMP_ROOT) / job_id
    job_dir.mkdir(parents=True, exist_ok=False)

    input_path = job_dir / file.filename

    try:
        # Save uploaded file
        with open(input_path, "wb") as f:
            f.write(await file.read())

        # Run analysis
        results = run_analysis(input_path)

        # Convert absolute paths to download URLs
        response = {}
        for key, path in results.items():
            response[key] = f"/download/{job_id}/{path.name}"

        return response

    except Exception as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{job_id}/{filename}")
def download_file(job_id: str, filename: str):
    """
    Download a generated file from a completed analysis job.
    """
    file_path = Path(TMP_ROOT) / job_id / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
    )
