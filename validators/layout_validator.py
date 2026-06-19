from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from typing import Dict, Any, List

class LayoutValidator:
    """
    Validates and automatically fixes layout, alignment, and formatting issues
    in generated Word documents to match the template standard.
    """
    @staticmethod
    def validate_and_fix(doc: Document) -> List[str]:
        """
        Validates the tables and text elements in the document.
        Fixes errors automatically and returns a list of warnings or modifications made.
        """
        modifications = []
        is_type_b = len(doc.tables) == 1 or (len(doc.tables) > 0 and len(doc.tables[0].rows) > 3 and "day" in "".join([c.text for c in doc.tables[0].rows[3].cells]).lower())

        if is_type_b:
            modifications.extend(LayoutValidator._validate_type_b(doc))
        else:
            modifications.extend(LayoutValidator._validate_type_a(doc))

        # Check and clean up body paragraphs spacing
        for p_idx, p in enumerate(doc.paragraphs):
            if "SIGNATURE" in p.text.upper() or "SIGNATURE" in p.text:
                if p.paragraph_format.space_before != Pt(12):
                    p.paragraph_format.space_before = Pt(12)
                    modifications.append(f"Adjusted spacing before signature paragraph P{p_idx}.")
            
            for run in p.runs:
                if run.font.name != 'Times New Roman':
                    run.font.name = 'Times New Roman'

        return list(set(modifications))

    @staticmethod
    def _validate_type_a(doc: Document) -> List[str]:
        modifications = []
        # Table 0 (Student Info Table)
        if len(doc.tables) > 0:
            table0 = doc.tables[0]
            for r_idx, row in enumerate(table0.rows):
                for c_idx, cell in enumerate(row.cells):
                    for p in cell.paragraphs:
                        if r_idx == 0:
                            if c_idx in [1, 3, 5] and p.alignment != WD_ALIGN_PARAGRAPH.CENTER:
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                modifications.append(f"Table 0 Row {r_idx} Col {c_idx} alignment fixed to CENTER.")
                        for run in p.runs:
                            if run.font.name != 'Times New Roman':
                                run.font.name = 'Times New Roman'
                            if run.font.size != Pt(11) and run.font.size != Pt(12):
                                run.font.size = Pt(11)

        # Table 1 (Tasks Table)
        if len(doc.tables) > 1:
            table1 = doc.tables[1]
            alignments = [
                WD_ALIGN_PARAGRAPH.CENTER,  # Date
                WD_ALIGN_PARAGRAPH.LEFT,    # Task Description
                WD_ALIGN_PARAGRAPH.CENTER,  # Tools/Technologies
                WD_ALIGN_PARAGRAPH.LEFT     # Outcome/Remarks
            ]
            expected_widths = [Inches(0.834), Inches(2.001), Inches(1.774), Inches(2.264)]

            for r_idx, row in enumerate(table1.rows):
                if not row.height:
                    row.height = Pt(20)
                
                for c_idx, cell in enumerate(row.cells):
                    if c_idx < len(expected_widths):
                        if abs(cell.width - expected_widths[c_idx]) > Inches(0.05):
                            cell.width = expected_widths[c_idx]
                            modifications.append(f"Table 1 Cell ({r_idx}, {c_idx}) width corrected.")

                    if cell.vertical_alignment != WD_CELL_VERTICAL_ALIGNMENT.CENTER:
                        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                        modifications.append(f"Table 1 Cell ({r_idx}, {c_idx}) vertical alignment set to CENTER.")

                    if r_idx == 0:
                        for p in cell.paragraphs:
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            for run in p.runs:
                                run.bold = True
                                run.font.name = 'Times New Roman'
                                run.font.size = Pt(11)
                    else:
                        for p in cell.paragraphs:
                            expected_align = alignments[c_idx % len(alignments)]
                            if p.alignment != expected_align:
                                p.alignment = expected_align
                            for run in p.runs:
                                if run.font.name != 'Times New Roman':
                                    run.font.name = 'Times New Roman'
                                if run.font.size != Pt(11):
                                    run.font.size = Pt(11)
        return modifications

    @staticmethod
    def _validate_type_b(doc: Document) -> List[str]:
        modifications = []
        if len(doc.tables) > 0:
            table = doc.tables[0]
            # Validating Row 0 to 2
            for r_idx in range(3):
                for cell in table.rows[r_idx].cells:
                    for p in cell.paragraphs:
                        for run in p.runs:
                            if run.font.name != 'Times New Roman':
                                run.font.name = 'Times New Roman'
                                modifications.append(f"Table 0 Font corrected in Row {r_idx}.")
                            if run.font.size != Pt(11):
                                run.font.size = Pt(11)

            # Validating Task rows (Row 4 to 9)
            # Col 0 (Day) -> Center, Col 1 (Date) -> Center, Col 2 (Login) -> Center, Col 3 (Logout) -> Center
            # Col 4 (Assigned) -> Left, Col 5 (Completed) -> Left, Col 6 (Learnings) -> Left
            alignments = [
                WD_ALIGN_PARAGRAPH.CENTER,  # Day
                WD_ALIGN_PARAGRAPH.CENTER,  # Date
                WD_ALIGN_PARAGRAPH.CENTER,  # Time of Login
                WD_ALIGN_PARAGRAPH.CENTER,  # Time of Logout
                WD_ALIGN_PARAGRAPH.LEFT,    # Tasks Assigned
                WD_ALIGN_PARAGRAPH.LEFT,    # Tasks Completed
                WD_ALIGN_PARAGRAPH.LEFT     # Learnings
            ]

            for r_idx in range(3, len(table.rows)):
                row = table.rows[r_idx]
                if not row.height:
                    row.height = Pt(20)

                for c_idx, cell in enumerate(row.cells):
                    if cell.vertical_alignment != WD_CELL_VERTICAL_ALIGNMENT.CENTER:
                        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                        modifications.append(f"Table Cell ({r_idx}, {c_idx}) vertical alignment set to CENTER.")

                    for p in cell.paragraphs:
                        expected_align = alignments[c_idx % len(alignments)]
                        if p.alignment != expected_align:
                            p.alignment = expected_align
                        for run in p.runs:
                            if run.font.name != 'Times New Roman':
                                run.font.name = 'Times New Roman'
                            if run.font.size != Pt(11):
                                run.font.size = Pt(11)
        return modifications
