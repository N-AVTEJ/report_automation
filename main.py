import os
import json
import zipfile
import shutil
import datetime
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import List, Dict, Any

from parser.history_parser import HistoryParser
from generators.content_improver import ContentImprover
from generators.doc_generator import DocGenerator
from validators.layout_validator import LayoutValidator
from validators.quality_checker import QualityChecker
from docx import Document

app = FastAPI(title="AI Internship Weekly Report Automation System")

# Constants
CONFIG_PATH = os.path.join("config", "config.json")
OUTPUTS_DIR = "outputs"

# Mount static files
app.mount("/static", StaticFiles(directory="ui/static"), name="static")

class ConfigModel(BaseModel):
    student_name: str
    branch: str
    section: str
    uid: str
    year: str
    term: str
    faculty_name: str
    designation: str
    department: str
    start_date: str
    gemini_api_key: str = ""
    template_file: str = "template 1.docx" # Dynamic template support

class ParseRequest(BaseModel):
    history_text: str

class GenerateTaskItem(BaseModel):
    task: str
    tools: str
    outcome: str

class GenerateWeekItem(BaseModel):
    week_num: int
    improved_tasks: List[GenerateTaskItem]

class GenerateRequest(BaseModel):
    config: ConfigModel
    weeks: List[GenerateWeekItem]


@app.get("/", response_class=HTMLResponse)
async def get_index():
    index_path = os.path.join("ui", "templates", "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Index file not found")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/config")
async def get_config():
    if not os.path.exists(CONFIG_PATH):
        return {
            "student_name": "", "branch": "", "section": "", "uid": "",
            "year": "", "term": "", "faculty_name": "", "designation": "",
            "department": "", "start_date": "2026-06-15", "gemini_api_key": "",
            "template_file": "template 1.docx"
        }
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            if "template_file" not in cfg:
                cfg["template_file"] = "template 1.docx"
            return cfg
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read config: {str(e)}")


@app.post("/api/config")
async def save_config(config: ConfigModel):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config.model_dump(), f, indent=2)
        return {"status": "success", "message": "Configuration saved successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save config: {str(e)}")


@app.post("/api/parse")
async def parse_history(req: ParseRequest):
    try:
        api_key = ""
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                api_key = cfg.get("gemini_api_key", "")

        raw_weeks = HistoryParser.parse(req.history_text)
        if not raw_weeks:
            return {"weeks": []}

        improver = ContentImprover(api_key=api_key)
        parsed_weeks = []
        for week in raw_weeks:
            improved_list = []
            for t in week["tasks"]:
                improved_item = improver.improve_task(t)
                improved_list.append(improved_item)
            
            # For template 2 (Type B), we need exactly 6 daily entries.
            # If we got fewer than 6 tasks, fill placeholders up to 6.
            while len(improved_list) < 6:
                improved_list.append({
                    "task": "-",
                    "tools": "-",
                    "outcome": "-"
                })

            parsed_weeks.append({
                "week_num": week["week_num"],
                "raw_text": week["raw_text"],
                "improved_tasks": improved_list
            })

        return {"weeks": parsed_weeks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse history: {str(e)}")


@app.post("/api/generate")
async def generate_reports(req: GenerateRequest):
    try:
        template_name = req.config.template_file
        template_path = os.path.join(".", template_name)
        
        if not os.path.exists(template_path):
            raise HTTPException(
                status_code=400, 
                detail=f"Template file '{template_name}' is missing in the project folder."
            )

        session_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_gen_dir = os.path.join(OUTPUTS_DIR, f"reports_{session_id}")
        os.makedirs(temp_gen_dir, exist_ok=True)

        config_dict = req.config.model_dump()
        generator = DocGenerator(template_path)
        
        qc_reports = {}
        generated_files = []

        for week_item in req.weeks:
            week_num = week_item.week_num
            filename = f"Week_{week_num}_Report.docx"
            file_path = os.path.join(temp_gen_dir, filename)

            tasks_dict_list = [t.model_dump() for t in week_item.improved_tasks]
            week_data = {
                "week_num": week_num,
                "tasks": [t["task"] for t in tasks_dict_list if t["task"] != "-"],
                "improved_tasks": tasks_dict_list
            }

            generator.generate_report(week_data, config_dict, file_path)

            doc = Document(file_path)
            LayoutValidator.validate_and_fix(doc)
            doc.save(file_path)

            doc_to_check = Document(file_path)
            qc_result = QualityChecker.run_checks(doc_to_check)
            qc_reports[filename] = qc_result
            
            generated_files.append(file_path)

        zip_filename = f"Weekly_Reports_{session_id}.zip"
        zip_path = os.path.join(OUTPUTS_DIR, zip_filename)
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in generated_files:
                zip_file.write(file_path, os.path.basename(file_path))

        shutil.rmtree(temp_gen_dir)

        return {
            "status": "success",
            "zip_url": f"/api/download/{zip_filename}",
            "qc_reports": qc_reports
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(OUTPUTS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Requested file not found")
    return FileResponse(file_path, media_type="application/octet-stream", filename=filename)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
