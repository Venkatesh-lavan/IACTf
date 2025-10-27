from venv import logger

import psycopg2
from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import List
import boto3, os, time
from datetime import datetime
from boto3.s3.transfer import TransferConfig
from botocore.config import Config

app = FastAPI()
S3_BUCKET = "lavan-upload"
MAX_SIZE = 25 * 1024 * 1024 * 1024  # 25GB

s3 = boto3.client('s3', config=Config(retries={'max_attempts': 3, 'mode': 'standard'}))
config = TransferConfig(
    multipart_threshold=100 * 1024 * 1024,
    multipart_chunksize=100 * 1024 * 1024,
    max_concurrency=20,
    use_threads=True,
)

templates = Jinja2Templates(directory="templates")

DATABASE_URL = ("dbname=tflavan "
                "user=lavan "
                "password=lavan1234 "
                "host=localhost "
                "port=5432 ")

def insert_file_metadata(file_name, file_size, uploaded_on, file_path):
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    logger.info(f"Inserting data to the FILE table")
    insert_query = """
        INSERT INTO file (file_name, file_size, uploaded_on, file_path)
        VALUES (%s, %s, %s, %s)
    """
    cur.execute(insert_query, (file_name, file_size, uploaded_on, file_path))
    logger.info(f"Successfully inserted {insert_query} into FILE table")
    conn.commit()
    cur.close()
    conn.close()

def format_file_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.2f} GB"

def fetch_all_files():
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute("SELECT file_id, file_name, file_size, uploaded_on FROM file ORDER BY uploaded_on DESC;")
    files = cur.fetchall()
    cur.close()
    conn.close()
    return files

@app.get("/", response_class=HTMLResponse)
async def main_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.post("/upload/")
async def upload_files(files: List[UploadFile] = File(...)):
    t0 = time.time()
    folder = datetime.now().strftime("%m%d%Y")
    uploaded, invalid = [], []
    for f in files:
        name = os.path.basename(f.filename)
        f.file.seek(0, os.SEEK_END)
        size = f.file.tell()
        f.file.seek(0)
        if size > MAX_SIZE:
            logger.warning(f"{name} too large ({size/1e9:.1f}GB)")
            raise HTTPException(400, f"File '{name}' exceeds 25GB limit")
        key = f"{folder}/{name}"
        try:
            t1 = time.time()
            s3.upload_fileobj(f.file, S3_BUCKET, key, Config=config)
            logger.info(f"Uploaded {name} ({size/1e6:.1f}MB) in {time.time()-t1:.1f}s")
            uploaded.append(name)
            insert_file_metadata(
                file_name=name,
                file_size=format_file_size(size),
                uploaded_on=datetime.now(),
                file_path=key
            )
        except Exception as e:
            logger.error(f"Failed {name}: {e}")
            raise HTTPException(500, str(e))

    if invalid:
        logger.warning(f"Invalid files: {invalid}")
        raise HTTPException(400, f"Invalid extensions: {', '.join(invalid)}")
    t_total = time.time() - t0
    return JSONResponse(content={
        "message": f"{len(uploaded)} files uploaded in {t_total:.1f}s",
        "uploaded": uploaded,
        "size": format_file_size(len(uploaded)),
        "time_taken": round(t_total, 2)
    })


@app.get("/listfiles/", response_class=HTMLResponse)
async def list_files(request: Request):
    files = fetch_all_files()
    return templates.TemplateResponse(
        "listfiles.html",
        {"request": request, "files": files}
    )
