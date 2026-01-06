from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uuid
import os
import shutil
import asyncio
import time
import json
import queue
from pathlib import Path

from core.analyze_gp import analyze_gp

# ======================
# 基本設定
# ======================

BASE_TMP = os.path.abspath("tmp/gp_analyzer")

CLEANUP_INTERVAL = 60  # 秒，每分鐘掃一次
JOB_TTL = 3600         # 秒，超過 1 小時的 job 就刪掉

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo 用，之後可以鎖
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent  # backend 的目錄
FRONTEND_STATIC = BASE_DIR.parent / "frontend" / "static"
FRONTEND_INDEX = BASE_DIR.parent / "frontend" / "index.html"

app.mount("/static", StaticFiles(directory=FRONTEND_STATIC), name="static")

@app.get("/")
async def serve_index():
    return FileResponse(FRONTEND_INDEX)

# ======================
# 清理過期的 tmp 資料夾
# ======================

async def cleanup_tmp_folder():
    base_path = Path("tmp/gp_analyzer")
    base_path.mkdir(parents=True, exist_ok=True)  # 確保目錄存在
    while True:
        for job_dir in base_path.iterdir():
            if job_dir.is_dir():
                # 如果最後修改時間超過 TTL，刪掉
                if time.time() - job_dir.stat().st_mtime > JOB_TTL:
                    shutil.rmtree(job_dir)
        await asyncio.sleep(CLEANUP_INTERVAL)

# 啟動時啟動 background task
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(cleanup_tmp_folder())

# ======================
# API: Analyze GP file with SSE progress
# ======================

@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    if not file.filename.endswith(".gp5"):
        raise HTTPException(status_code=400, detail="Only .gp5 files supported")

    async def generate_progress():
        # 1 只在這裡生成一次 job_id
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(BASE_TMP, job_id)
        os.makedirs(job_dir, exist_ok=True)

        # 2 儲存上傳的 gp5
        input_path = os.path.join(job_dir, file.filename)
        with open(input_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        base = os.path.splitext(file.filename)[0]
        download_urls = {
            "txt": f"/download/{job_id}/{base}.txt",
            "musicxml": f"/download/{job_id}/{base}.musicxml",
            "analyzed_gp": f"/download/{job_id}/{base}_analyzed.gp5",
            "jianpu": f"/download/{job_id}/{base}_jianpu.txt",
        }

        # Thread-safe queue for progress messages
        progress_queue = queue.Queue()
        analysis_done = asyncio.Event()
        analysis_error = [None]
        
        def progress_callback(message: str):
            # Put message in thread-safe queue
            progress_queue.put(message)
        
        async def run_analysis():
            try:
                # Run analysis in a thread pool to avoid blocking
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    lambda: analyze_gp(input_path, job_dir, progress_callback=progress_callback)
                )
                analysis_done.set()
            except Exception as e:
                analysis_error[0] = str(e)
                analysis_done.set()
        
        # Start analysis task
        analysis_task = asyncio.create_task(run_analysis())
        
        try:
            # Send progress messages as they arrive
            while not analysis_done.is_set() or not progress_queue.empty():
                try:
                    # Check for messages in thread-safe queue
                    message = progress_queue.get_nowait()
                    data = json.dumps({'type': 'progress', 'message': message})
                    yield f"data: {data}\n\n"
                except queue.Empty:
                    # No message, wait a bit and check again
                    await asyncio.sleep(0.1)
                    if analysis_done.is_set() and progress_queue.empty():
                        break
                    continue
            
            # Wait for analysis to complete
            await analysis_task
            
            if analysis_error[0]:
                error_data = json.dumps({'type': 'error', 'message': analysis_error[0]})
                yield f"data: {error_data}\n\n"
            else:
                # Clear progress and send completion
                clear_data = json.dumps({'type': 'clear'})
                yield f"data: {clear_data}\n\n"
                complete_data = json.dumps({'type': 'complete', 'message': 'Task Completed!', 'downloads': download_urls})
                yield f"data: {complete_data}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        generate_progress(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# ======================
# API: Download files
# ======================

@app.get("/download/{job_id}/{filename}")
def download(job_id: str, filename: str):
    file_path = os.path.join(BASE_TMP, job_id, filename)

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/octet-stream",
    )