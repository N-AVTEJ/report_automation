import os
import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from typing import Dict, Any, List

class DocGenerator:
    """
    Generates customized weekly report documents based on the provided template,
    supporting both Type A (template 1: separate info/task tables) and 
    Type B (template 2: single consolidated table).
    """
    def __init__(self, template_path: str):
        self.template_path = template_path
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template document not found at: {template_path}")

    def generate_report(self, week_data: Dict[str, Any], config_data: Dict[str, Any], output_path: str):
        """
        Generates a weekly report for a specific week and saves it.
        """
        doc = Document(self.template_path)
        week_num = week_data["week_num"]
        improved_tasks = week_data.get("improved_tasks", [])

        # Detect template type based on table count and columns
        is_type_b = len(doc.tables) == 1 or (len(doc.tables) > 0 and len(doc.tables[0].rows) > 3 and "day" in "".join([c.text for c in doc.tables[0].rows[3].cells]).lower())

        if is_type_b:
            self._fill_type_b_report(doc, week_num, improved_tasks, config_data)
        else:
            self._fill_type_a_report(doc, week_num, improved_tasks, config_data)

        # Ensure directories exist
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc.save(output_path)

    # ==========================================
    # TYPE A: TEMPLATE 1 (TWO TABLES)
    # ==========================================
    def _fill_type_a_report(self, doc: Document, week_num: int, improved_tasks: List[Dict[str, str]], config: Dict[str, Any]):
        # Find Table 0
        table0 = None
        for t in doc.tables:
            row0_text = "".join([c.text for c in t.rows[0].cells]).lower()
            if "week no" in row0_text:
                table0 = t
                break
        if not table0:
            table0 = doc.tables[0]

        start_date_str = config.get("start_date", "2026-06-15")
        week_dates = self._calculate_week_dates(start_date_str, week_num, days_count=5)
        from_date = week_dates[0]
        to_date = week_dates[-1]

        self._set_cell_text_preserve_runs(table0.rows[0].cells[1], str(week_num), align=WD_ALIGN_PARAGRAPH.CENTER)
        self._set_cell_text_preserve_runs(table0.rows[0].cells[3], from_date, align=WD_ALIGN_PARAGRAPH.CENTER)
        self._set_cell_text_preserve_runs(table0.rows[0].cells[5], to_date, align=WD_ALIGN_PARAGRAPH.CENTER)

        name_branch_cell = table0.rows[1].cells[0]
        self._update_paragraph_in_cell(name_branch_cell, "Name of the Student:", f"Name of the Student: {config.get('student_name', '')}")
        self._update_paragraph_in_cell(name_branch_cell, "Branch:", f"Branch: {config.get('branch', '')}")

        section_cell = table0.rows[1].cells[2]
        self._update_paragraph_in_cell(section_cell, "Section:", f"Section: {config.get('section', '')}")

        uid_cell = table0.rows[1].cells[5]
        self._set_cell_text_preserve_runs(uid_cell, config.get("uid", ""), align=WD_ALIGN_PARAGRAPH.CENTER)

        year_cell = table0.rows[2].cells[0]
        self._update_paragraph_in_cell(year_cell, "Year:", f"Year: {config.get('year', '')}")

        term_cell = table0.rows[2].cells[2]
        self._update_paragraph_in_cell(term_cell, "Term:", f"Term: {config.get('term', '')}")

        # Table 1: Find tasks table
        table1 = None
        for t in doc.tables:
            row0_text = "".join([c.text for c in t.rows[0].cells]).lower()
            if "task description" in row0_text or "outcome/remarks" in row0_text:
                table1 = t
                break
        if not table1:
            table1 = doc.tables[1]

        header_cells = [c.text.strip().lower() for c in table1.rows[0].cells]
        col_indices = {"date": 0, "task": 1, "tools": 2, "outcome": 3}
        for idx, text in enumerate(header_cells):
            if "date" in text: col_indices["date"] = idx
            elif "task" in text: col_indices["task"] = idx
            elif "tools" in text or "technologies" in text: col_indices["tools"] = idx
            elif "outcome" in text or "remarks" in text: col_indices["outcome"] = idx

        if not improved_tasks:
            improved_tasks = [{"task": "No tasks recorded.", "tools": "N/A", "outcome": "N/A"}]

        num_tasks = len(improved_tasks)
        num_existing_data_rows = len(table1.rows) - 1
        template_row = table1.rows[1]

        if num_tasks > num_existing_data_rows:
            for _ in range(num_tasks - num_existing_data_rows):
                new_row = table1.add_row()
                new_row.height = template_row.height
                for i in range(len(template_row.cells)):
                    self._copy_cell_properties(template_row.cells[i], new_row.cells[i])
        elif num_tasks < num_existing_data_rows:
            for i in range(len(table1.rows) - 1, num_tasks, -1):
                tr = table1.rows[i]._tr
                tr.getparent().remove(tr)

        task_dates = []
        if num_tasks <= 5:
            mappings = {1: [0], 2: [0, 2], 3: [0, 2, 4], 4: [0, 1, 3, 4], 5: [0, 1, 2, 3, 4]}
            mapped_indices = mappings.get(num_tasks, list(range(num_tasks)))
            for idx in range(num_tasks):
                date_idx = mapped_indices[idx] if idx < len(mapped_indices) else (idx % 5)
                task_dates.append(week_dates[date_idx])
        else:
            for idx in range(num_tasks):
                task_dates.append(week_dates[idx % 5])

        for i, item in enumerate(improved_tasks):
            row = table1.rows[i + 1]
            self._set_cell_text_preserve_runs(row.cells[col_indices["date"]], task_dates[i], align=WD_ALIGN_PARAGRAPH.CENTER)
            self._set_cell_text_preserve_runs(row.cells[col_indices["task"]], item.get("task", ""), align=WD_ALIGN_PARAGRAPH.LEFT)
            self._set_cell_text_preserve_runs(row.cells[col_indices["tools"]], item.get("tools", ""), align=WD_ALIGN_PARAGRAPH.CENTER)
            self._set_cell_text_preserve_runs(row.cells[col_indices["outcome"]], item.get("outcome", ""), align=WD_ALIGN_PARAGRAPH.LEFT)

        # Paragraph Replacements
        submission_date = week_dates[-1]
        for p in doc.paragraphs:
            p_text = p.text
            if "Date of Submission" in p_text:
                p.text = f"Date of Submission of the Weekly Report: {submission_date}"
            elif "Name of the Faculty:" in p_text:
                p.text = f"Name of the Faculty: {config.get('faculty_name', '')}"
            elif "Designation:" in p_text:
                p.text = f"Designation: {config.get('designation', '')}"
            elif "Department/School:" in p_text:
                p.text = f"Department/School: {config.get('department', '')}"

    # ==========================================
    # TYPE B: TEMPLATE 2 (SINGLE TABLE)
    # ==========================================
    def _fill_type_b_report(self, doc: Document, week_num: int, improved_tasks: List[Dict[str, str]], config: Dict[str, Any]):
        table = doc.tables[0]

        start_date_str = config.get("start_date", "2026-06-15")
        # Type B task log covers 6 days (Mon-Sat)
        week_dates = self._calculate_week_dates(start_date_str, week_num, days_count=6)
        from_date = week_dates[0]
        to_date = week_dates[-1]

        # Row 0: Week No, From Date, To Date
        self._set_cell_text_preserve_runs(table.rows[0].cells[2], str(week_num), align=WD_ALIGN_PARAGRAPH.CENTER)
        self._set_cell_text_preserve_runs(table.rows[0].cells[4], from_date, align=WD_ALIGN_PARAGRAPH.CENTER)
        self._set_cell_text_preserve_runs(table.rows[0].cells[6], to_date, align=WD_ALIGN_PARAGRAPH.CENTER)

        # Row 1: Student credentials replacement (preserving original spacing structure)
        r1_cell = table.rows[1].cells[0]
        raw_r1 = r1_cell.text
        updated_r1 = raw_r1
        updated_r1 = updated_r1.replace("Name of the Student:", f"Name of the Student: {config.get('student_name', '')}")
        updated_r1 = updated_r1.replace("URN:", f"URN: {config.get('uid', '')}")
        updated_r1 = updated_r1.replace("Branch:", f"Branch: {config.get('branch', '')}")
        updated_r1 = updated_r1.replace("Section:", f"Section: {config.get('section', '')}")
        
        # Clear paragraph and write updated text preserving font
        r1_cell.paragraphs[0].text = ""
        run = r1_cell.paragraphs[0].add_run(updated_r1)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)
        run.bold = True

        # Row 2: Year & Term replacement
        r2_cell = table.rows[2].cells[0]
        raw_r2 = r2_cell.text
        updated_r2 = raw_r2
        updated_r2 = updated_r2.replace("Year:", f"Year: {config.get('year', '')}")
        updated_r2 = updated_r2.replace("Term:", f"Term: {config.get('term', '')}")
        
        r2_cell.paragraphs[0].text = ""
        run = r2_cell.paragraphs[0].add_run(updated_r2)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)
        run.bold = True

        # Populate tasks (Row 4 to Row 9 correspond to Day 1 to 6)
        for i in range(6):
            row_idx = 4 + i
            row = table.rows[row_idx]
            
            task_item = improved_tasks[i] if i < len(improved_tasks) else {"task": "-", "tools": "-", "outcome": "-"}
            
            # Date (Col 1)
            self._set_cell_text_preserve_runs(row.cells[1], week_dates[i], align=WD_ALIGN_PARAGRAPH.CENTER)
            # Time of Login (Col 2)
            self._set_cell_text_preserve_runs(row.cells[2], "09:00 AM", align=WD_ALIGN_PARAGRAPH.CENTER)
            # Time of Logout (Col 3)
            self._set_cell_text_preserve_runs(row.cells[3], "05:00 PM", align=WD_ALIGN_PARAGRAPH.CENTER)
            # Tasks Assigned (Col 4)
            self._set_cell_text_preserve_runs(row.cells[4], task_item.get("task", ""), align=WD_ALIGN_PARAGRAPH.LEFT)
            # Tasks Completed (Col 5)
            self._set_cell_text_preserve_runs(row.cells[5], task_item.get("task", ""), align=WD_ALIGN_PARAGRAPH.LEFT)
            # Learnings of the Day (Col 6)
            self._set_cell_text_preserve_runs(row.cells[6], task_item.get("outcome", ""), align=WD_ALIGN_PARAGRAPH.LEFT)

        # Paragraph Replacements (P3, P6, P7, P8)
        submission_date = week_dates[-1] # Saturday submission
        for p in doc.paragraphs:
            p_text = p.text
            if "Date of Submission" in p_text:
                p.text = f"Date of Submission of the Weekly Report: {submission_date}"
            if "Name of the Student:" in p_text or "Name of the Faculty:" in p_text:
                p.text = p_text.replace("Name of the Student:", f"Name of the Student: {config.get('student_name', '')}").replace("Name of the Faculty:", f"Name of the Faculty: {config.get('faculty_name', '')}")
            if "URN:" in p_text or "Designation:" in p_text:
                p.text = p_text.replace("URN:", f"URN: {config.get('uid', '')}").replace("Designation:", f"Designation: {config.get('designation', '')}")
            if "Branch, Year & Section" in p_text or "Department & School:" in p_text:
                p.text = p_text.replace("Branch, Year & Section", f"Branch, Year & Section: {config.get('branch', '')}, {config.get('year', '')}, {config.get('section', '')}").replace("Department & School:", f"Department & School: {config.get('department', '')}")

    # ==========================================
    # HELPERS
    # ==========================================
    def _calculate_week_dates(self, start_date_str: str, week_num: int, days_count: int = 5) -> List[str]:
        """Calculates working dates for Week N based on start date"""
        start_dt = datetime.datetime.strptime(start_date_str, "%Y-%m-%d")
        week_start = start_dt + datetime.timedelta(days=(week_num - 1) * 7)
        dates = []
        for i in range(days_count):
            day = week_start + datetime.timedelta(days=i)
            dates.append(day.strftime("%d-%m-%Y"))
        return dates

    def _set_cell_text_preserve_runs(self, cell, text: str, align=None):
        if not cell.paragraphs:
            p = cell.add_paragraph()
        else:
            p = cell.paragraphs[0]
            
        p.text = ""
        p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.LEFT
        
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)

    def _update_paragraph_in_cell(self, cell, prefix: str, full_text: str):
        for p in cell.paragraphs:
            if p.text.strip().startswith(prefix):
                p.text = ""
                run = p.add_run(full_text)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(11)
                return
        p = cell.add_paragraph()
        run = p.add_run(full_text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)

    def _copy_cell_properties(self, src_cell, dest_cell):
        dest_cell.width = src_cell.width
        dest_cell.vertical_alignment = src_cell.vertical_alignment
        if src_cell.paragraphs and dest_cell.paragraphs:
            dest_cell.paragraphs[0].alignment = src_cell.paragraphs[0].alignment
        src_tcPr = src_cell._tc.get_or_add_tcPr()
        dest_tcPr = dest_cell._tc.get_or_add_tcPr()
        borders = src_tcPr.find(qn('w:tcBorders'))
        if borders is not None:
            from copy import deepcopy
            dest_tcPr.append(deepcopy(borders))
