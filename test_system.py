import os
import json
from parser.history_parser import HistoryParser
from generators.content_improver import ContentImprover
from generators.doc_generator import DocGenerator
from validators.layout_validator import LayoutValidator
from validators.quality_checker import QualityChecker
from docx import Document

def test_pipeline():
    print("=== Testing Parser ===")
    history_text = """
    Week 1
    Learned UI/UX fundamentals.
    Created wireframes in Figma.
    Designed mobile and desktop layouts.
    Studied user experience principles.

    Week 2
    Learned HTML and CSS.
    Built responsive web pages.
    Implemented Flexbox and Grid layouts.
    """
    
    parsed = HistoryParser.parse(history_text)
    assert len(parsed) == 2, f"Expected 2 weeks, parsed {len(parsed)}"
    print("Parser test: PASSED")
    
    print("\n=== Testing Content Improver ===")
    improver = ContentImprover() # Rules-based engine (no API key)
    week1_improved = []
    for task in parsed[0]["tasks"]:
        imp = improver.improve_task(task)
        week1_improved.append(imp)
        assert imp["task"] != ""
        assert imp["tools"] != ""
        assert imp["outcome"] != ""
    print("Content Improver test: PASSED")

    config = {
        "student_name": "M. Navtej",
        "branch": "CSE",
        "section": "B",
        "uid": "241U1R1045",
        "year": "2",
        "term": "4",
        "faculty_name": "Dr. Jane Smith",
        "designation": "Associate Professor",
        "department": "Department of Computer Science & Engineering",
        "start_date": "2026-06-15"
    }

    # Test Template 1
    print("\n=== Testing Template 1.docx ===")
    if os.path.exists("template 1.docx"):
        generator1 = DocGenerator("template 1.docx")
        
        week_data1 = {
            "week_num": 1,
            "tasks": [t["task"] for t in week1_improved],
            "improved_tasks": week1_improved
        }

        output_path1 = os.path.join("outputs", "Test_Template1_Week1.docx")
        generator1.generate_report(week_data1, config, output_path1)
        
        doc1 = Document(output_path1)
        LayoutValidator.validate_and_fix(doc1)
        doc1.save(output_path1)
        
        qc_result1 = QualityChecker.run_checks(Document(output_path1))
        print(f"Template 1 QC Passed: {qc_result1['passed']}")
        for check in qc_result1["checks"]:
            print(f"  Check: {check['check']} -> {check['status']} ({check['message']})")
        assert qc_result1["passed"] == True
    else:
        print("template 1.docx not found in workspace root.")

    # Test Template 2
    print("\n=== Testing Template 2.docx ===")
    if os.path.exists("template 2.docx"):
        generator2 = DocGenerator("template 2.docx")
        
        # Pad task list for template 2 to 6 days
        week2_improved = list(week1_improved)
        while len(week2_improved) < 6:
            week2_improved.append({
                "task": "-",
                "tools": "-",
                "outcome": "-"
            })

        week_data2 = {
            "week_num": 1,
            "tasks": [t["task"] for t in week2_improved if t["task"] != "-"],
            "improved_tasks": week2_improved
        }

        output_path2 = os.path.join("outputs", "Test_Template2_Week1.docx")
        generator2.generate_report(week_data2, config, output_path2)
        
        doc2 = Document(output_path2)
        LayoutValidator.validate_and_fix(doc2)
        doc2.save(output_path2)
        
        qc_result2 = QualityChecker.run_checks(Document(output_path2))
        print(f"Template 2 QC Passed: {qc_result2['passed']}")
        for check in qc_result2["checks"]:
            print(f"  Check: {check['check']} -> {check['status']} ({check['message']})")
        assert qc_result2["passed"] == True
    else:
        print("template 2.docx not found in workspace root.")

    print("\n=== ALL TESTS PASSED! ===")

if __name__ == "__main__":
    test_pipeline()
