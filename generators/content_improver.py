import json
import re
import requests
from typing import Dict, Any, List

class ContentImprover:
    """
    Improves raw internship notes into professional task descriptions,
    identifies tools, and generates outcomes using rules-based dictionary
    or Gemini API if configured.
    """
    def __init__(self, api_key: str = ""):
        self.api_key = api_key

        # Rich offline dictionary of common internship topics
        self.rules_db = [
            {
                "keywords": [r"\bflask\b"],
                "task": "Studied Flask routing, application structure, and API development.",
                "tools": "Flask, Python",
                "outcome": "Gained understanding of Flask application architecture and request-response lifecycle."
            },
            {
                "keywords": [r"\bhtml\b", r"\bcss\b"],
                "task": "Learned HTML5 semantic structure and advanced CSS3 styling methodologies.",
                "tools": "HTML5, CSS3, Flexbox, Grid",
                "outcome": "Acquired the ability to construct responsive, accessible, and structured web layouts."
            },
            {
                "keywords": [r"\bfigma\b", r"\bui\b", r"\bux\b", r"\bwireframe\b", r"\blayout\b"],
                "task": "Explored UI/UX design principles, user personas, and wireframing techniques.",
                "tools": "Figma, UI/UX Design Tools",
                "outcome": "Developed interactive mobile and desktop mockups prioritizing user experience."
            },
            {
                "keywords": [r"\bpython\b"],
                "task": "Studied Python core concepts, data structures, and object-oriented programming.",
                "tools": "Python 3",
                "outcome": "Developed a solid foundation in Python script writing and basic algorithmic logic."
            },
            {
                "keywords": [r"\breact\b", r"\bjs\b", r"\bjavascript\b"],
                "task": "Learned modern JavaScript ES6+ features and React component lifecycle management.",
                "tools": "React.js, JavaScript, Node.js",
                "outcome": "Built interactive components utilizing hooks, state, and props for SPA development."
            },
            {
                "keywords": [r"\bsql\b", r"\bdatabase\b", r"\bmysql\b", r"\bpostgresql\b", r"\bdbms\b"],
                "task": "Learned relational database concepts, query optimization, and schema design.",
                "tools": "SQL, MySQL, PostgreSQL",
                "outcome": "Successfully wrote complex queries, joins, and established database constraints."
            },
            {
                "keywords": [r"\bgit\b", r"\bgithub\b", r"\bversion control\b"],
                "task": "Learned collaborative software workflows and Git branching strategies.",
                "tools": "Git, GitHub",
                "outcome": "Gained competency in code version control, pull requests, and conflict resolution."
            },
            {
                "keywords": [r"\bpandas\b", r"\bnumpy\b", r"\bdata analysis\b"],
                "task": "Explored Pandas DataFrames and NumPy arrays for data cleaning and manipulation.",
                "tools": "Pandas, NumPy, Python",
                "outcome": "Developed skills to filter, clean, transform, and analyze raw datasets efficiently."
            },
            {
                "keywords": [r"\bdjango\b"],
                "task": "Studied Django framework architecture, MVT pattern, and built-in ORM system.",
                "tools": "Django, Python, SQLite",
                "outcome": "Acquired understanding of full-stack web applications, authentication, and database migrations."
            },
            {
                "keywords": [r"\bapi\b", r"\brest\b", r"\bendpoint\b"],
                "task": "Designed and tested RESTful API endpoints and integrated third-party web services.",
                "tools": "FastAPI, Postman, JSON",
                "outcome": "Successfully established structured JSON payloads and managed request parameters."
            }
        ]

    def improve_task(self, raw_task: str) -> Dict[str, str]:
        """
        Improves a single raw task. If api_key is present, attempts to use Gemini.
        Otherwise, falls back to local rules-based engine.
        """
        raw_task = raw_task.strip()
        if not raw_task:
            return {"task": "", "tools": "", "outcome": ""}

        # Attempt Gemini if key is provided
        if self.api_key:
            try:
                improved = self._improve_via_gemini(raw_task)
                if improved:
                    return improved
            except Exception as e:
                # Log or ignore, fallback to local rules
                print(f"Gemini API Error: {e}. Falling back to rules engine.")

        # Local Rules-based engine
        for rule in self.rules_db:
            for kw in rule["keywords"]:
                if re.search(kw, raw_task, re.IGNORECASE):
                    # Found match, return rule values
                    return {
                        "task": rule["task"],
                        "tools": rule["tools"],
                        "outcome": rule["outcome"]
                    }

        # General generic expansion fallback if no keyword matches
        cleaned = re.sub(r'^(learned|studied|built|developed|created|implemented|explored)\s+', '', raw_task, flags=re.IGNORECASE)
        tool_detected = self._detect_tools(raw_task)
        
        # Professional transformations based on verbs
        if raw_task.lower().startswith("learned"):
            task = f"Studied and understood the concepts of {cleaned}."
            outcome = f"Acquired theoretical knowledge and practical familiarity with {cleaned}."
        elif raw_task.lower().startswith("built") or raw_task.lower().startswith("created") or raw_task.lower().startswith("developed"):
            task = f"Designed, developed, and implemented {cleaned}."
            outcome = f"Successfully deployed functional prototype of {cleaned} for project requirements."
        elif raw_task.lower().startswith("implemented"):
            task = f"Configured and integrated {cleaned} functionality."
            outcome = f"Enhanced application feature set by incorporating {cleaned}."
        else:
            task = f"Explored and worked on {raw_task}."
            outcome = f"Gained core familiarity with {raw_task} and its implementation details."

        return {
            "task": task,
            "tools": tool_detected if tool_detected else "Python",
            "outcome": outcome
        }

    def _detect_tools(self, text: str) -> str:
        """Helper to extract common tool names from text to populate tools field"""
        common_tools = ["Figma", "HTML", "CSS", "Python", "SQL", "Flask", "React", "Git", "GitHub", "Django", "FastAPI", "Docker", "Pandas", "NumPy", "C++", "Java", "JavaScript"]
        found = []
        for t in common_tools:
            if re.search(r'\b' + re.escape(t) + r'\b', text, re.IGNORECASE):
                found.append(t)
        return ", ".join(found)

    def _improve_via_gemini(self, raw_task: str) -> Dict[str, str]:
        """Calls Google Gemini API to improve the task description"""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        
        prompt = (
            "You are an AI assistant helping an intern write weekly reports. "
            "Convert the following short raw notes into professional, formal academic language suitable for a university internship report. "
            "Respond ONLY with a JSON object containing the keys: 'task', 'tools', and 'outcome'. Do not write any markdown code block wraps (like ```json), just the raw JSON. "
            "Keep them concise and clear. "
            "Example input: 'Learned Flask'\n"
            "Example output: {\"task\": \"Learned Flask routing and application structure.\", \"tools\": \"Flask, Python\", \"outcome\": \"Gained understanding of Flask application architecture and request handling.\"}\n\n"
            f"Input: '{raw_task}'"
        )
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        headers = {'Content-Type': 'application/json'}
        
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            res_data = response.json()
            text_response = res_data['candidates'][0]['content']['parts'][0]['text'].strip()
            # Remove any markdown wrapping if LLM returned it anyway
            if text_response.startswith("```"):
                text_response = re.sub(r'^```(?:json)?\n|```$', '', text_response, flags=re.MULTILINE)
            text_response = text_response.strip()
            data = json.loads(text_response)
            return {
                "task": data.get("task", ""),
                "tools": data.get("tools", ""),
                "outcome": data.get("outcome", "")
            }
        return {}
