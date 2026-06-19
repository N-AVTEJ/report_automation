# AI Internship Weekly Report Automation System

An automated, web-based system designed to streamline and standardise the creation of weekly internship reports from raw student logs. The system parses weekly history text, uses either a rule-based engine or Gemini AI to improve task descriptions, formats them dynamically into MS Word templates, verifies/fixes document layout, and runs automated quality checks on the output.

---

## 🚀 Features

- **Multi-Template Support**: Dynamically works with:
  - **Template 1**: A weekly narrative summary layout.
  - **Template 2**: A structured daily task table layout (requiring 6 daily entries).
- **History Parsing**: Automated chunking of raw, freeform text by weeks (e.g., `Week 1`, `Week 2`).
- **Content Improver (AI & Rule-Based)**: 
  - **LLM Engine**: Generates professional descriptions of tasks, tools used, and outcomes using the Gemini API.
  - **Fallback Engine**: Local rule-based processing if no API key is provided.
- **Dynamic DOCX Generation**: Fills placeholder tags and injects weekly tables using `python-docx`.
- **Layout Validation & Auto-Fixing**: Ensures proper page breaks, cell alignment, font standardization, and table borders.
- **Quality Assurance Checks**: Performs automated QA checks on generated reports, flagging empty values, unresolved placeholders, and incorrect structures.
- **FastAPI Web UI**: Interactive web dashboard for configuration management, history parsing, report editing, and batch zip downloading.

---

## 📂 Project Structure

```text
report_automation/
├── main.py                   # FastAPI backend server & API endpoints
├── test_system.py            # Automated pipeline & integration test script
├── config/
│   └── config.json           # User configuration (Student metadata & API settings)
├── parser/
│   └── history_parser.py     # Chunks raw text logs into structured weeks
├── generators/
│   ├── content_improver.py   # Enhances tasks with tools/outcomes (Gemini + fallback)
│   └── doc_generator.py      # Generates DOCX files using Word templates
├── validators/
│   ├── layout_validator.py   # Format verification and table layout styling
│   └── quality_checker.py    # Rule-based QA/validation engine for output files
├── ui/
│   ├── templates/
│   │   └── index.html        # Web application user interface
│   └── static/               # Assets, styles, and client-side scripts
├── templates/                # Store templates and document blueprints
├── outputs/                  # Directory where generated DOCX and ZIP files are stored
├── template 1.docx           # Default Narrative Template
└── template 2.docx           # Default Table/Daily Breakdown Template
```

---

## 🛠️ Getting Started

### 1. Prerequisites

Ensure you have Python 3.8+ installed on your machine.

### 2. Installation

Clone this repository and install the required dependencies:

```bash
pip install fastapi uvicorn python-docx pydantic google-generativeai
```

### 3. Run the Web Application

Start the FastAPI development server:

```bash
python main.py
```

Open your browser and navigate to:
```
http://127.0.0.1:8000
```

### 4. Running the Integration Tests

To run the automated pipeline test suite:

```bash
python test_system.py
```

---

## ⚙️ Configuration

The application allows saving student details and system configurations via the UI, which persists to `config/config.json`:

| Config Parameter | Description |
| :--- | :--- |
| `student_name` | Name of the student |
| `branch` | Academic Branch (e.g. CSE) |
| `section` | Academic Section |
| `uid` | Student ID |
| `year` | Current Academic Year |
| `term` | Current Term / Semester |
| `faculty_name` | Assigned Mentor/Faculty Name |
| `designation` | Mentor Designation |
| `department` | Mentor Department |
| `start_date` | Date of internship start |
| `gemini_api_key` | Optional Gemini API key for advanced content generation |
| `template_file` | Template file to use (`template 1.docx` or `template 2.docx`) |

---

## 🔄 System Workflow

1. **Input & Parse**: User pastes raw, informal weekly updates into the UI. The [history_parser.py](file:///c:/Users/navtej/OneDrive/Documents/PROJECTS/report_automation/report_automation/parser/history_parser.py) extracts weekly logs.
2. **Refine & Improve**: The [content_improver.py](file:///c:/Users/navtej/OneDrive/Documents/PROJECTS/report_automation/report_automation/generators/content_improver.py) processes the entries, identifying the technical **Task**, **Tools**, and **Outcome**.
3. **Generate**: The [doc_generator.py](file:///c:/Users/navtej/OneDrive/Documents/PROJECTS/report_automation/report_automation/generators/doc_generator.py) populates the selected `.docx` template with student details and task descriptions.
4. **Validate & Fix**: The [layout_validator.py](file:///c:/Users/navtej/OneDrive/Documents/PROJECTS/report_automation/report_automation/validators/layout_validator.py) standardizes styles and alignments.
5. **QA Review**: The [quality_checker.py](file:///c:/Users/navtej/OneDrive/Documents/PROJECTS/report_automation/report_automation/validators/quality_checker.py) runs rule validations on generated documents.
6. **Download**: The backend packages all validated documents into a `.zip` archive for download.
