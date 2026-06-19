import re
from typing import List, Dict, Any

class HistoryParser:
    """
    Parses natural language internship weekly history into structured week data.
    """
    @staticmethod
    def parse(raw_text: str) -> List[Dict[str, Any]]:
        """
        Parses history text and splits it by week numbers.
        Returns a list of dicts:
        [
            {
                "week_num": int,
                "raw_text": str,
                "tasks": list of str
            }
        ]
        """
        if not raw_text or not raw_text.strip():
            return []

        # Regular expression to match "Week X" or "Week: X" or "WEEK X" (case-insensitive)
        week_pattern = re.compile(r'(?i)(?:^|\n)\s*(?:Week\s*:?\s*(\d+))')
        
        # Find all week headers and their positions
        matches = list(week_pattern.finditer(raw_text))
        
        if not matches:
            # If no week headers detected, treat everything as week 1
            return [{
                "week_num": 1,
                "raw_text": raw_text.strip(),
                "tasks": HistoryParser.extract_tasks(raw_text)
            }]

        weeks = []
        for i, match in enumerate(matches):
            week_num = int(match.group(1))
            start_pos = match.end()
            
            # End position is the start of the next week match, or the end of the string
            if i + 1 < len(matches):
                end_pos = matches[i + 1].start()
            else:
                end_pos = len(raw_text)
                
            week_content = raw_text[start_pos:end_pos].strip()
            tasks = HistoryParser.extract_tasks(week_content)
            
            weeks.append({
                "week_num": week_num,
                "raw_text": week_content,
                "tasks": tasks
            })
            
        # Sort weeks by week number
        weeks.sort(key=lambda x: x["week_num"])
        return weeks

    @staticmethod
    def extract_tasks(content: str) -> List[str]:
        """
        Extracts individual tasks from a week's content block.
        Cleans up bullets, dashes, and empty lines.
        """
        lines = content.split('\n')
        tasks = []
        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue
            # Remove leading bullet points, dashes, numbers (e.g. "1.", "- ", "* ", "• ")
            cleaned = re.sub(r'^\s*[-*•\d\.\)]\s*', '', line_str)
            cleaned = cleaned.strip()
            if cleaned:
                tasks.append(cleaned)
        return tasks
