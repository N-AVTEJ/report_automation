from docx import Document
from typing import Dict, Any, List

class QualityChecker:
    """
    Quality Check Engine that runs validation checks on generated weekly reports
    and reports issues like empty cells, missing week numbers, missing dates,
    formatting mismatches, or layout overflow. Supports both Type A and Type B formats.
    """
    @staticmethod
    def run_checks(doc: Document) -> Dict[str, Any]:
        """
        Runs quality checks and returns a summary report.
        """
        is_type_b = len(doc.tables) == 1 or (len(doc.tables) > 0 and len(doc.tables[0].rows) > 3 and "day" in "".join([c.text for c in doc.tables[0].rows[3].cells]).lower())

        if is_type_b:
            return QualityChecker._run_type_b_checks(doc)
        else:
            return QualityChecker._run_type_a_checks(doc)

    @staticmethod
    def _run_type_a_checks(doc: Document) -> Dict[str, Any]:
        results = []
        passed = True

        if len(doc.tables) < 2:
            results.append({
                "check": "Template Integrity",
                "status": "FAIL",
                "message": f"Expected at least 2 tables, found {len(doc.tables)}."
            })
            passed = False
            return {"passed": passed, "checks": results}
        else:
            results.append({
                "check": "Template Integrity",
                "status": "PASS",
                "message": "Template structure (tables) is intact."
            })

        table0 = doc.tables[0]
        week_text = table0.rows[0].cells[1].text.strip()
        if not week_text:
            results.append({
                "check": "Week Number Check",
                "status": "FAIL",
                "message": "Week number is missing in Table 0."
            })
            passed = False
        else:
            results.append({
                "check": "Week Number Check",
                "status": "PASS",
                "message": f"Week number '{week_text}' is set."
            })

        from_date = table0.rows[0].cells[3].text.strip()
        to_date = table0.rows[0].cells[5].text.strip()
        if not from_date or not to_date:
            results.append({
                "check": "Date Assignment",
                "status": "FAIL",
                "message": "Start Date or End Date is empty in student info table."
            })
            passed = False
        else:
            results.append({
                "check": "Date Assignment",
                "status": "PASS",
                "message": f"Date range {from_date} to {to_date} is set."
            })

        uid_val = table0.rows[1].cells[5].text.strip()
        if not uid_val:
            results.append({
                "check": "UID Population",
                "status": "WARN",
                "message": "UID cell is empty."
            })
        else:
            results.append({
                "check": "UID Population",
                "status": "PASS",
                "message": "UID is successfully populated."
            })

        table1 = doc.tables[1]
        empty_cells = 0
        missing_task_details = False

        for r_idx in range(1, len(table1.rows)):
            row = table1.rows[r_idx]
            for c_idx in range(len(row.cells)):
                cell_text = row.cells[c_idx].text.strip()
                if not cell_text:
                    empty_cells += 1
                    if c_idx == 1:
                        missing_task_details = True

        if missing_task_details:
            results.append({
                "check": "Task Content Validation",
                "status": "FAIL",
                "message": "One or more rows have empty Task Descriptions."
            })
            passed = False
        elif empty_cells > 0:
            results.append({
                "check": "Task Content Validation",
                "status": "WARN",
                "message": f"Found {empty_cells} empty cell(s) in tasks table."
            })
        else:
            results.append({
                "check": "Task Content Validation",
                "status": "PASS",
                "message": "All task rows are fully populated."
            })

        font_mismatch = False
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        for run in p.runs:
                            if run.font.name and run.font.name != "Times New Roman":
                                font_mismatch = True
                                break

        if font_mismatch:
            results.append({
                "check": "Font Face Consistency",
                "status": "WARN",
                "message": "Found non-Times New Roman fonts. Autosaved copies will fix this automatically."
            })
        else:
            results.append({
                "check": "Font Face Consistency",
                "status": "PASS",
                "message": "All table cells use Times New Roman font."
            })

        return {"passed": passed, "checks": results}

    @staticmethod
    def _run_type_b_checks(doc: Document) -> Dict[str, Any]:
        results = []
        passed = True

        if len(doc.tables) < 1:
            results.append({
                "check": "Template Integrity",
                "status": "FAIL",
                "message": "No tables found in the document."
            })
            passed = False
            return {"passed": passed, "checks": results}
        else:
            results.append({
                "check": "Template Integrity",
                "status": "PASS",
                "message": "Template structure (consolidated table) is intact."
            })

        table = doc.tables[0]
        # Week number: Row 0, Cell 2
        week_text = table.rows[0].cells[2].text.strip()
        if not week_text:
            results.append({
                "check": "Week Number Check",
                "status": "FAIL",
                "message": "Week number is missing in consolidated table."
            })
            passed = False
        else:
            results.append({
                "check": "Week Number Check",
                "status": "PASS",
                "message": f"Week number '{week_text}' is set."
            })

        # Dates: Row 0, Cell 4 (From) and Cell 6 (To)
        from_date = table.rows[0].cells[4].text.strip()
        to_date = table.rows[0].cells[6].text.strip()
        if not from_date or not to_date:
            results.append({
                "check": "Date Assignment",
                "status": "FAIL",
                "message": "Start Date or End Date is empty in consolidated table."
            })
            passed = False
        else:
            results.append({
                "check": "Date Assignment",
                "status": "PASS",
                "message": f"Date range {from_date} to {to_date} is set."
            })

        # Check credentials in Row 1
        cred_text = table.rows[1].cells[0].text.strip()
        if "URN: 2" not in cred_text:
            results.append({
                "check": "UID Population",
                "status": "WARN",
                "message": "Credentials URN / Reg No is not populated in Table 0."
            })
        else:
            results.append({
                "check": "UID Population",
                "status": "PASS",
                "message": "Student credentials successfully populated."
            })

        # Check Tasks completed (Row 4 to 9)
        empty_tasks = 0
        for r_idx in range(4, 10):
            if r_idx < len(table.rows):
                row = table.rows[r_idx]
                task_comp = row.cells[5].text.strip()
                if not task_comp or task_comp == "-":
                    empty_tasks += 1

        if empty_tasks > 0:
            results.append({
                "check": "Task Content Validation",
                "status": "WARN",
                "message": f"Found {empty_tasks} daily task log row(s) with empty or placeholder tasks."
            })
        else:
            results.append({
                "check": "Task Content Validation",
                "status": "PASS",
                "message": "All 6 working day task logs are fully populated."
            })

        # Font consistency check
        font_mismatch = False
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for run in p.runs:
                        if run.font.name and run.font.name != "Times New Roman":
                            font_mismatch = True
                            break

        if font_mismatch:
            results.append({
                "check": "Font Face Consistency",
                "status": "WARN",
                "message": "Found non-Times New Roman fonts. Autosaved copies will fix this automatically."
            })
        else:
            results.append({
                "check": "Font Face Consistency",
                "status": "PASS",
                "message": "All table cells use Times New Roman font."
            })

        return {"passed": passed, "checks": results}
