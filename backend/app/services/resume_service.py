import io
import re
import zipfile
from typing import Optional

from defusedxml import ElementTree as ET

from fastapi import HTTPException

SKILL_CATALOG = {
    "languages": [
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
        "sql", "php", "ruby", "swift", "kotlin", "scala", "r", "bash", "html", "css",
    ],
    "frameworks_tools": [
        "react", "next.js", "vue", "angular", "node.js", "express", "django",
        "flask", "fastapi", "spring", "flutter", ".net", "graphql", "rest",
        "git", "docker", "kubernetes", "terraform", "jenkins", "ci/cd", "linux",
        "redis", "kafka", "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy",
        "excel", "tableau", "power bi", "figma", "jira", "salesforce",
    ],
    "cloud_data": [
        "aws", "azure", "gcp", "postgresql", "mysql", "mongodb", "sqlite",
        "snowflake", "bigquery", "spark", "airflow", "etl", "warehouse",
        "microservices", "api", "cloud", "serverless", "analytics",
    ],
    "business_domain": [
        "product", "roadmap", "stakeholder", "kpi", "agile", "scrum", "budget",
        "forecasting", "accounting", "gaap", "ifrs", "audit", "valuation",
        "dcf", "portfolio", "risk", "crm", "pipeline", "negotiation", "revenue",
        "recruitment", "onboarding", "employee", "compliance", "policy",
    ],
    "soft_leadership": [
        "leadership", "led", "managed", "mentored", "team", "collaboration",
        "communication", "presentation", "ownership", "strategy", "cross-functional",
    ],
}

ROLE_SKILLS = {
    "software_engineer": [
        "python", "javascript", "typescript", "java", "sql", "git", "docker",
        "rest", "api", "microservices", "aws", "ci/cd", "linux", "testing", "scale",
    ],
    "data_scientist": [
        "python", "sql", "pandas", "numpy", "scikit-learn", "analytics",
        "tableau", "power bi", "etl", "aws", "r", "statistics", "modeling",
    ],
    "ai_ml": [
        "python", "pytorch", "tensorflow", "scikit-learn", "numpy", "pandas",
        "docker", "aws", "gcp", "api", "nlp", "llm", "training", "inference",
    ],
    "product_manager": [
        "roadmap", "stakeholder", "kpi", "agile", "scrum", "analytics",
        "sql", "figma", "jira", "strategy", "communication", "leadership", "launch",
    ],
    "accounting": [
        "accounting", "gaap", "ifrs", "audit", "excel", "budget",
        "forecasting", "compliance", "sql", "reconciliation", "tax",
    ],
    "sales": [
        "crm", "salesforce", "pipeline", "negotiation", "revenue",
        "communication", "presentation", "forecasting", "client", "quota",
    ],
    "banking": [
        "valuation", "dcf", "portfolio", "risk", "excel", "accounting",
        "forecasting", "compliance", "analytics", "sql", "equity",
    ],
    "hr": [
        "recruitment", "onboarding", "employee", "policy", "compliance",
        "communication", "leadership", "conflict", "training", "retention",
    ],
}

SECTION_PATTERNS = {
    "summary": r"\b(summary|objective|profile|about me|professional summary)\b",
    "experience": r"\b(experience|employment|work history|career history|internships?)\b",
    "education": r"\b(education|academic|university|degree|b\.?tech|b\.?sc|m\.?sc|mba|bachelor|master)\b",
    "skills": r"\b(skills|technologies|tech stack|technical skills|competencies|tools)\b",
    "projects": r"\b(projects?|portfolio|selected work|case stud(y|ies))\b",
    "certifications": r"\b(certifications?|certificates?|licenses?|awards?|achievements?)\b",
}

ACTION_VERBS = [
    "achieved", "architected", "automated", "built", "created", "delivered",
    "designed", "developed", "drove", "engineered", "improved", "increased",
    "launched", "led", "managed", "mentored", "migrated", "negotiated",
    "optimized", "orchestrated", "reduced", "resolved", "scaled", "shipped",
    "spearheaded", "streamlined", "transformed",
]

WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "assisted in",
    "duties included", "hardworking", "team player", "self-starter",
    "references available", "synergy", "go-getter",
]

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "will", "have",
    "are", "you", "our", "not", "but", "all", "can", "into", "more", "about",
    "who", "has", "been", "they", "their", "role", "work", "team", "years",
    "experience", "skills", "ability", "strong", "using", "preferred", "required",
    "must", "good", "knowledge", "understanding", "including", "across", "within",
}


def _token_pattern(term: str) -> re.Pattern:
    escaped = re.escape(term.lower())
    prefix = r"(?<![a-z0-9])" if term[0].isalnum() else ""
    suffix = r"(?![a-z0-9])" if term[-1].isalnum() else ""
    # Prevent "c" matching "c++" or "java" matching "javascript"
    return re.compile(f"{prefix}{escaped}{suffix}")


def _has_term(text_lower: str, term: str) -> bool:
    if term == "r":
        return bool(re.search(r"(?<![a-z0-9])r(?![a-z0-9+#])", text_lower))
    return bool(_token_pattern(term).search(text_lower))


def extract_resume_text(content: bytes, filename: str) -> str:
    name = (filename or "").lower()
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader
            return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(content)).pages)
        if name.endswith(".docx"):
            max_xml_bytes = 5 * 1024 * 1024
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                info = zf.getinfo("word/document.xml")
                if info.file_size > max_xml_bytes:
                    raise HTTPException(status_code=413, detail="Document XML exceeds safe size limit")
                with zf.open(info) as xf:
                    xml_bytes = xf.read(max_xml_bytes + 1)
                if len(xml_bytes) > max_xml_bytes:
                    raise HTTPException(status_code=413, detail="Document XML exceeds safe size limit")
            root = ET.fromstring(xml_bytes)
            paragraphs = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    line = "".join(t.text for t in p.iter() if t.tag.endswith("}t") and t.text)
                    if line.strip():
                        paragraphs.append(line.strip())
            return "\n".join(paragraphs)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Could not read this document") from exc
    return content.decode("utf-8", errors="ignore")


def _extract_jd_terms(jd_text: str) -> list[str]:
    known_terms = set()
    for items in SKILL_CATALOG.values():
        known_terms.update(items)
    for items in ROLE_SKILLS.values():
        known_terms.update(items)

    jd_lower = jd_text.lower()
    matched = sorted(t for t in known_terms if _has_term(jd_lower, t))
    if len(matched) >= 6:
        return matched[:20]

    # Supplement with frequent meaningful words from the job description
    words = re.findall(r"[a-z][a-z0-9+#.\-]{2,}", jd_lower)
    counts: dict[str, int] = {}
    for w in words:
        w = w.strip(".")
        if w in STOPWORDS or len(w) < 3 or w in matched:
            continue
        counts[w] = counts.get(w, 0) + 1
    extras = [w for w, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    return (matched + extras)[:20]


def analyze_resume_content(
    text: str,
    target_role: str = "general",
    job_description: str = "",
) -> dict:
    cleaned = re.sub(r"[ \t]+", " ", text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="No readable text in this file")

    text_lower = cleaned.lower()
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    words = re.findall(r"\b[\w+#.-]+\b", cleaned)
    word_count = len(words)

    # 1. Contact info (max 15)
    has_email = bool(re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", cleaned))
    has_phone = bool(re.search(r"(?:\+?\d[\d\s\-().]{7,}\d)", cleaned))
    has_linkedin = bool(re.search(r"linkedin\.com/in/|linkedin\.com/", text_lower))
    has_github_or_portfolio = bool(re.search(r"github\.com/|gitlab\.com/|https?://(?!.*linkedin)", text_lower))
    contact = {
        "email": has_email,
        "phone": has_phone,
        "linkedin": has_linkedin,
        "portfolio_or_github": has_github_or_portfolio,
    }
    contact_score = min(15, (5 if has_email else 0) + (4 if has_phone else 0) + (3 if has_linkedin else 0) + (3 if has_github_or_portfolio else 0))

    # 2. Sections (max 20)
    sections_found = {name: bool(re.search(pat, text_lower)) for name, pat in SECTION_PATTERNS.items()}
    core_sections = ["experience", "education", "skills", "projects"]
    core_hits = sum(1 for s in core_sections if sections_found[s])
    optional_hits = (1 if sections_found["summary"] else 0) + (1 if sections_found["certifications"] else 0)
    sections_score = min(20, core_hits * 4 + optional_hits * 2)

    # 3. Skills & role match (max 25)
    skills_by_category = {}
    all_found_skills: list[str] = []
    for cat, items in SKILL_CATALOG.items():
        found = [k for k in items if _has_term(text_lower, k)]
        skills_by_category[cat] = found
        all_found_skills.extend(found)
    all_found_skills = sorted(set(all_found_skills))

    role_key = (target_role or "general").strip().lower()
    role_target_list = ROLE_SKILLS.get(role_key, [])
    role_matched = [k for k in role_target_list if _has_term(text_lower, k)]
    role_missing = [k for k in role_target_list if not _has_term(text_lower, k)]

    if role_target_list:
        role_ratio = len(role_matched) / len(role_target_list)
        skill_depth = min(1.0, len(all_found_skills) / 10)
        skills_score = round((role_ratio * 0.65 + skill_depth * 0.35) * 25)
    else:
        skills_score = min(25, len(all_found_skills) * 2)

    # 4. Measurable impact & action verbs (max 25)
    metric_matches = re.findall(
        r"(?:\b\d+(?:\.\d+)?%|\$\s?\d[\d,.]*[kmb]?|₹\s?\d[\d,.]*[kmb]?|\b\d+(?:\.\d+)?x\b|\b\d[\d,]*\+?\s*(?:users|clients|customers|requests|ms|seconds|hours|days|projects|engineers|members|sales|downloads|revenue|tickets)\b)",
        text_lower,
    )
    found_verbs = [v for v in ACTION_VERBS if _has_term(text_lower, v)]
    found_weak = [p for p in WEAK_PHRASES if p in text_lower]

    impact_pts = min(15, len(metric_matches) * 3)
    verb_pts = min(10, len(found_verbs) * 2)
    impact_score = max(0, min(25, impact_pts + verb_pts - min(4, len(found_weak) * 2)))

    # 5. Writing & length/formatting (max 15)
    bullet_lines = sum(1 for ln in lines if re.match(r"^(?:[-*•▪◦‣]|\d+[.)])\s+", ln))
    length_pts = 8 if 220 <= word_count <= 950 else (5 if 100 <= word_count < 220 or 950 < word_count <= 1300 else 2)
    bullet_pts = 4 if bullet_lines >= 4 else (2 if bullet_lines >= 1 else 0)
    cliche_pts = 3 if not found_weak else max(0, 3 - len(found_weak))
    writing_score = min(15, length_pts + bullet_pts + cliche_pts)

    total_score = max(0, min(100, contact_score + sections_score + skills_score + impact_score + writing_score))

    # Optional Job Description match
    jd_match: Optional[dict] = None
    if job_description and job_description.strip():
        jd_terms = _extract_jd_terms(job_description)
        jd_matched = [t for t in jd_terms if _has_term(text_lower, t)]
        jd_missing = [t for t in jd_terms if t not in jd_matched]
        pct = round((len(jd_matched) / len(jd_terms)) * 100) if jd_terms else 0
        jd_match = {
            "match_percent": pct,
            "matched_keywords": jd_matched,
            "missing_keywords": jd_missing,
        }

    # Strengths & actionable improvements
    strengths: list[str] = []
    improvements: list[str] = []

    if has_email and has_phone:
        strengths.append("Core contact details (email and phone) are present.")
    else:
        missing_c = [k for k, ok in (("email", has_email), ("phone", has_phone)) if not ok]
        improvements.append(f"Add missing contact details: {', '.join(missing_c)}.")

    if not has_linkedin and not has_github_or_portfolio:
        improvements.append("Include a LinkedIn, GitHub, or portfolio link.")
    else:
        strengths.append("Includes professional profile or portfolio links.")

    missing_sections = [s.title() for s in core_sections if not sections_found[s]]
    if not missing_sections:
        strengths.append("All core sections (Experience, Education, Skills, Projects) detected.")
    else:
        improvements.append(f"Add clear headings for: {', '.join(missing_sections)}.")

    if len(metric_matches) >= 3:
        strengths.append(f"Strong use of measurable results ({len(metric_matches)} metrics found).")
    else:
        improvements.append("Quantify your achievements with numbers (e.g., '% faster', '$ saved', 'users served').")

    if len(found_verbs) >= 4:
        strengths.append(f"Uses strong action verbs ({', '.join(found_verbs[:4])}).")
    else:
        improvements.append("Start bullet points with strong action verbs like Built, Led, Reduced, or Automated.")

    if found_weak:
        improvements.append(f"Replace passive/cliché phrases: {', '.join(found_weak[:4])}.")

    if word_count < 180:
        improvements.append(f"Resume looks brief ({word_count} words). Aim for roughly 300–750 words with concrete project/work details.")
    elif word_count > 1050:
        improvements.append(f"Resume is long ({word_count} words). Trim older or redundant bullets to stay concise.")
    else:
        strengths.append(f"Concise length ({word_count} words).")

    if bullet_lines == 0:
        improvements.append("Use bullet points for experience and projects so recruiters can scan quickly.")

    if role_missing:
        improvements.append(f"Consider highlighting relevant {role_key.replace('_', ' ')} skills if you have them: {', '.join(role_missing[:6])}.")

    if jd_match and jd_match["missing_keywords"]:
        improvements.append(f"Job description keywords not found: {', '.join(jd_match['missing_keywords'][:6])}.")

    # Preserve legacy found_keywords behavior for existing tests & callers
    legacy_keywords = ["python", "java", "leadership", "project", "managed", "scale", "team", "communication", "sql", "aws"]
    found_legacy = [k for k in legacy_keywords if _has_term(text_lower, k)]
    combined_found = sorted(set(found_legacy + all_found_skills))

    if total_score >= 80:
        summary = "Strong resume with solid structure, skills, and measurable impact."
    elif total_score >= 60:
        summary = "Good foundation. Adding quantified impact and missing target skills will raise it further."
    else:
        summary = "Needs tighter structure and clearer evidence of skills and outcomes."

    return {
        "status": "success",
        "score": total_score,
        "target_role": role_key,
        "word_count": word_count,
        "bullet_count": bullet_lines,
        "metrics_found": len(metric_matches),
        "found_keywords": combined_found,
        "skills_by_category": skills_by_category,
        "role_match": {
            "matched": role_matched,
            "missing": role_missing,
            "percent": round((len(role_matched) / len(role_target_list)) * 100) if role_target_list else None,
        },
        "jd_match": jd_match,
        "sections": sections_found,
        "contact": contact,
        "action_verbs": found_verbs,
        "weak_phrases": found_weak,
        "breakdown": {
            "contact": {"score": contact_score, "max": 15},
            "sections": {"score": sections_score, "max": 20},
            "skills": {"score": skills_score, "max": 25},
            "impact": {"score": impact_score, "max": 25},
            "writing": {"score": writing_score, "max": 15},
        },
        "strengths": strengths,
        "improvements": improvements,
        "feedback": f"{summary} Found {len(all_found_skills)} recognized skills and {len(metric_matches)} measurable metrics.",
    }
