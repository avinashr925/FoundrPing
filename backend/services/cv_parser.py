"""Rule-based CV parser for PDF, DOCX, and plain text.

Uses pypdf / python-docx, regex patterns, section detection, and a curated
330+ tech skills taxonomy. Zero paid APIs; parses in-memory without writing
uploaded CVs to disk.
"""

import io
import json
import re
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from backend.schemas import ProjectItem, UserProfilePayload

TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "data" / "skills_taxonomy.json"

INDIAN_CITIES = [
    "Bengaluru", "Bangalore", "Delhi NCR", "New Delhi", "Delhi", "Gurugram",
    "Gurgaon", "Noida", "Mumbai", "Hyderabad", "Pune", "Chennai", "Remote",
]

CITY_NORMALIZATION = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "new delhi": "Delhi NCR",
    "delhi": "Delhi NCR",
    "delhi ncr": "Delhi NCR",
    "gurugram": "Delhi NCR",
    "gurgaon": "Delhi NCR",
    "noida": "Delhi NCR",
    "mumbai": "Mumbai",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
    "chennai": "Chennai",
    "remote": "Remote",
}

INTEREST_KEYWORDS = {
    "AI / ML": ["ai", "machine learning", "deep learning", "llm", "nlp", "computer vision", "generative ai", "agents", "rag"],
    "DevTools": ["devtools", "developer tools", "cli", "sdk", "open source", "open-source", "observability", "compiler"],
    "Fintech": ["fintech", "payments", "upi", "banking", "trading", "lending", "credit"],
    "SaaS": ["saas", "b2b", "cloud platform", "workflow", "automation", "analytics"],
    "HealthTech": ["healthtech", "healthcare", "medical", "diagnostics", "clinical"],
    "Climate / EV": ["climate", "ev", "electric vehicle", "battery", "energy", "sustainability", "cleantech"],
    "DeepTech / Robotics": ["robotics", "ros", "drone", "satellite", "aerospace", "embedded", "hardware"],
    "Cybersecurity": ["security", "cybersecurity", "appsec", "infosec", "vulnerability", "ctf"],
}

ROLE_PATTERNS = [
    "Backend Engineer", "Full-Stack Engineer", "Frontend Engineer", "ML Engineer",
    "AI Engineer", "Software Engineer", "SWE Intern", "SDE Intern",
    "Data Engineer", "Systems Engineer", "DevOps Engineer", "Mobile Engineer",
    "Robotics Engineer", "Security Engineer",
]


def load_taxonomy() -> tuple[list[str], dict[str, str]]:
    data = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    skills: list[str] = []
    for cat_skills in data["categories"].values():
        skills.extend(cat_skills)
    aliases = {k.lower(): v for k, v in data.get("aliases", {}).items()}
    return skills, aliases


ALL_SKILLS, SKILL_ALIASES = load_taxonomy()


def extract_text_from_bytes(content: bytes, filename: str) -> str:
    """Extracts plain text from PDF or DOCX bytes completely in memory."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    parts.append(row_txt)
        return "\n".join(parts)
    raise ValueError("Unsupported file type. Upload a .pdf or .docx file.")


def extract_skills(text: str) -> list[str]:
    """Matches text against the 330+ skill taxonomy and alias map."""
    found: dict[str, str] = {}
    lower_text = text.lower()

    for skill in ALL_SKILLS:
        escaped = re.escape(skill.lower())
        # Word-boundary tolerant match for symbols like C++, C#, .NET
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
        if re.search(pattern, lower_text):
            found[skill.lower()] = skill

    for alias, canonical in SKILL_ALIASES.items():
        escaped = re.escape(alias)
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
        if re.search(pattern, lower_text):
            found[canonical.lower()] = canonical

    # Preserve canonical taxonomy order
    ordered = [s for s in ALL_SKILLS if s.lower() in found]
    return ordered


def _split_sections(text: str) -> dict[str, list[str]]:
    """Splits CV text into coarse sections using common resume headings."""
    heading_map = {
        "education": ("education", "academics", "academic background"),
        "experience": ("experience", "work experience", "internships", "employment"),
        "projects": ("projects", "key projects", "personal projects", "academic projects"),
        "skills": ("skills", "technical skills", "tech stack", "technologies"),
    }
    sections: dict[str, list[str]] = {"header": [], "education": [], "experience": [], "projects": [], "skills": [], "other": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        clean = re.sub(r"[:\-_|•]+", "", line).strip().lower()
        matched_sec = None
        if len(clean) <= 35:
            for sec, keys in heading_map.items():
                if clean in keys or any(clean.startswith(k) for k in keys):
                    matched_sec = sec
                    break
        if matched_sec:
            current = matched_sec
            continue
        sections[current].append(line)
    return sections


def _extract_name(lines: list[str]) -> str:
    for line in lines[:5]:
        cleaned = re.sub(r"[^A-Za-z .'-]", "", line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4 and not any(tok in cleaned.lower() for tok in ("resume", "curriculum", "vitae", "email", "github", "linkedin", "phone")):
            return cleaned
    return "Student Candidate"


def _extract_education(edu_lines: list[str], full_text: str) -> tuple[str | None, str | None, int | None]:
    search_space = "\n".join(edu_lines) if edu_lines else full_text
    college = None
    college_patterns = [
        r"(IIT\s+[A-Za-z]+|NIT\s+[A-Za-z]+|IIIT\s+[A-Za-z]+|BITS\s+Pilani(?:\s+[A-Za-z]+)?|DTU|NSUT|VIT(?:\s+[A-Za-z]+)?|SRM[^\n,]*|Manipal[^\n,]*|Jadavpur\s+University|Anna\s+University|Delhi\s+Technological\s+University|PES\s+University|RV\s+College[^\n,]*|COEP[^\n,]*|VJTI[^\n,]*|IISc[^\n,]*)",
        r"([A-Z][A-Za-z0-9&.,' ]+(?:Institute of Technology|University|College of Engineering|Institute of Information Technology))",
    ]
    for pat in college_patterns:
        m = re.search(pat, search_space, re.IGNORECASE)
        if m:
            college = re.sub(r"\s+", " ", m.group(1)).strip(" ,|-")
            break

    degree = None
    deg_match = re.search(r"\b(B\.?\s?Tech|B\.?\s?E\.?|M\.?\s?Tech|M\.?\s?S\.?|B\.?\s?Sc|M\.?\s?Sc|Dual\s+Degree|BCA|MCA)(?:\s+(?:in\s+)?[A-Za-z &]+)?", search_space, re.IGNORECASE)
    if deg_match:
        degree = re.sub(r"\s+", " ", deg_match.group(0)).strip(" ,|-")[:80]

    grad_year = None
    years = [int(y) for y in re.findall(r"\b(20[1-3][0-9])\b", search_space)]
    if years:
        grad_year = max(years)

    return college, degree, grad_year


def _extract_projects(project_lines: list[str]) -> list[ProjectItem]:
    if not project_lines:
        return []
    items: list[ProjectItem] = []
    current_name: str | None = None
    current_desc: list[str] = []

    for line in project_lines:
        is_bullet = line.startswith(("-", "•", "*"))
        looks_like_title = not is_bullet and len(line) <= 75 and (
            "|" in line or "—" in line or " - " in line or len(line.split()) <= 8
        )
        if looks_like_title:
            if current_name:
                desc_text = " ".join(current_desc).strip()
                items.append(ProjectItem(name=current_name, description=desc_text[:280], tech_stack=extract_skills(f"{current_name} {desc_text}")))
            parts = re.split(r"\s+[|\-—]\s+", line, maxsplit=1)
            current_name = parts[0].strip(" :•-*")[:80]
            current_desc = [parts[1].strip()] if len(parts) > 1 else []
        else:
            cleaned = line.lstrip("-•* ").strip()
            if current_name is None:
                current_name = cleaned[:60]
            else:
                current_desc.append(cleaned)

    if current_name:
        desc_text = " ".join(current_desc).strip()
        items.append(ProjectItem(name=current_name, description=desc_text[:280], tech_stack=extract_skills(f"{current_name} {desc_text}")))

    return items[:4]


def _extract_experience(exp_lines: list[str]) -> list[str]:
    entries: list[str] = []
    for line in exp_lines:
        cleaned = line.lstrip("-•* ").strip()
        if len(cleaned) >= 6 and not line.startswith(("-", "•", "*")):
            entries.append(cleaned[:140])
        elif not entries and len(cleaned) >= 6:
            entries.append(cleaned[:140])
    return entries[:5]


def _infer_interests(text: str, skills: list[str]) -> list[str]:
    blob = f"{text.lower()} {' '.join(s.lower() for s in skills)}"
    interests: list[str] = []
    for sector, kws in INTEREST_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(kw)}\b", blob) for kw in kws):
            interests.append(sector)
    return interests[:4]


def _infer_target_roles(text: str, skills: list[str]) -> list[str]:
    lower = text.lower()
    roles: list[str] = []
    for role in ROLE_PATTERNS:
        if role.lower() in lower:
            roles.append(role)
    if not roles:
        skill_set = {s.lower() for s in skills}
        if skill_set & {"pytorch", "tensorflow", "llm", "rag", "scikit-learn", "nlp", "computer vision"}:
            roles.append("ML Engineer Intern")
        if skill_set & {"fastapi", "django", "go", "postgresql", "node.js", "spring boot", "microservices"}:
            roles.append("Backend Engineer Intern")
        if skill_set & {"react", "next.js", "typescript", "tailwind css", "vue.js"}:
            roles.append("Full-Stack Engineer Intern")
        if not roles:
            roles.append("SWE Intern")
    return roles[:3]


def _extract_cities(text: str) -> list[str]:
    lower = text.lower()
    cities: list[str] = []
    for raw in INDIAN_CITIES:
        if re.search(rf"\b{re.escape(raw.lower())}\b", lower):
            norm = CITY_NORMALIZATION.get(raw.lower(), raw)
            if norm not in cities:
                cities.append(norm)
    return cities


def parse_cv_text(text: str) -> tuple[UserProfilePayload, list[str]]:
    """Extracts structured student profile facts from raw CV text."""
    sections = _split_sections(text)
    skills = extract_skills(text)
    name = _extract_name(sections["header"] or text.splitlines())
    college, degree, grad_year = _extract_education(sections["education"], text)
    projects = _extract_projects(sections["projects"])
    past_experience = _extract_experience(sections["experience"])
    interests = _infer_interests(text, skills)
    target_roles = _infer_target_roles(text, skills)
    preferred_cities = _extract_cities(text)

    notes: list[str] = []
    notes.append(f"Detected {len(skills)} technical skills from curated {len(ALL_SKILLS)}-skill taxonomy.")
    if not college:
        notes.append("Could not detect college name automatically — please fill it in before confirming.")
    if not projects:
        notes.append("No dedicated Projects section detected — add 1-2 projects for stronger cold-email hooks.")
    if not preferred_cities:
        notes.append("No preferred city detected — select your target hubs (e.g., Bengaluru, Delhi NCR, Remote).")

    summary_lines = [line.strip() for line in (sections["header"][1:4] if len(sections["header"]) > 1 else [])]
    payload = UserProfilePayload(
        name=name,
        college=college,
        degree=degree,
        grad_year=grad_year,
        skills=skills,
        interests=interests,
        target_roles=target_roles,
        projects=projects,
        past_experience=past_experience,
        preferred_cities=preferred_cities or ["Bengaluru", "Remote"],
        raw_summary=" ".join(summary_lines)[:300] or None,
        persist_opt_in=False,
    )
    return payload, notes


def get_sample_profile() -> UserProfilePayload:
    """Returns a realistic, grounded sample SWE student profile for 1-click demo."""
    return UserProfilePayload(
        name="Aarav Mehta",
        college="IIT Madras",
        degree="B.Tech in Computer Science and Engineering",
        grad_year=2027,
        skills=[
            "Python", "TypeScript", "React", "FastAPI", "PostgreSQL",
            "Docker", "Kubernetes", "PyTorch", "LLM", "RAG", "Redis", "Go",
        ],
        interests=["AI / ML", "DevTools", "SaaS", "Fintech"],
        target_roles=["Backend Engineer Intern", "AI Engineer Intern", "Full-Stack Engineer Intern"],
        projects=[
            ProjectItem(
                name="TraceLite",
                description="Built an OpenTelemetry-compatible FastAPI trace collector with ClickHouse ingestion and React flamegraph UI handling 8k spans/sec.",
                tech_stack=["Python", "FastAPI", "React", "TypeScript", "ClickHouse", "OpenTelemetry"],
            ),
            ProjectItem(
                name="IndicDocRAG",
                description="Implemented hybrid BM25 + dense vector retrieval pipeline in PyTorch for bilingual technical documentation Q&A.",
                tech_stack=["Python", "PyTorch", "RAG", "PostgreSQL", "Docker"],
            ),
        ],
        past_experience=[
            "Backend Engineering Intern at a campus-incubated SaaS team (built async webhook retries and Stripe billing integration)",
        ],
        preferred_cities=["Bengaluru", "Chennai", "Remote"],
        raw_summary="Final-year CS undergrad interested in developer infrastructure, applied AI systems, and high-throughput backend engineering.",
        persist_opt_in=False,
    )
