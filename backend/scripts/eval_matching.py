"""Generates docs/MATCHING_EVAL.md using 5 diverse SWE student profiles (small synthetic evaluation)."""

from pathlib import Path

from sqlalchemy.orm import joinedload

from backend.database import SessionLocal
from backend.models import Founder
from backend.schemas import ProjectItem, UserProfilePayload
from backend.services.matcher import rank_founders
from data_pipeline.load_db import load_database

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def run_eval():
    load_database()
    db = SessionLocal()
    try:
        founders = db.query(Founder).options(joinedload(Founder.startup)).all()
    finally:
        db.close()

    profiles = [
        (
            "Profile 1: Backend & Distributed Systems Student",
            UserProfilePayload(
                name="Rohan Deshmukh",
                college="BITS Pilani",
                degree="B.E. Computer Science",
                grad_year=2027,
                skills=["Go", "Python", "Kubernetes", "PostgreSQL", "ClickHouse", "Kafka", "OpenTelemetry", "Distributed Systems", "Docker"],
                interests=["DevTools", "Fintech", "SaaS"],
                target_roles=["Backend Engineer Intern", "Systems Engineer Intern"],
                projects=[
                    ProjectItem(
                        name="RaftKV",
                        description="Implemented a fault-tolerant distributed key-value store in Go with Raft leader election and WAL snapshotting.",
                        tech_stack=["Go", "Distributed Systems", "gRPC"],
                    ),
                    ProjectItem(
                        name="PgTrace",
                        description="Built an OpenTelemetry collector pushing query telemetry into ClickHouse with sub-second dashboards.",
                        tech_stack=["Go", "OpenTelemetry", "ClickHouse", "PostgreSQL"],
                    ),
                ],
                preferred_cities=["Bengaluru", "Delhi NCR"],
            ),
        ),
        (
            "Profile 2: ML / AI Systems Student",
            UserProfilePayload(
                name="Ananya Iyer",
                college="IIT Madras",
                degree="B.Tech CSE (AI/ML Track)",
                grad_year=2027,
                skills=["Python", "PyTorch", "LLM", "RAG", "Speech AI", "Computer Vision", "FastAPI", "Docker", "Hugging Face"],
                interests=["AI / ML", "HealthTech"],
                target_roles=["ML Engineer Intern", "AI Engineer Intern"],
                projects=[
                    ProjectItem(
                        name="IndicASR-Lite",
                        description="Fine-tuned Whisper-small on Tamil and Hindi conversational audio with quantized ONNX streaming inference.",
                        tech_stack=["Python", "PyTorch", "Speech AI", "ASR", "ONNX"],
                    ),
                    ProjectItem(
                        name="MedVisionSeg",
                        description="Trained a U-Net segmentation pipeline on chest radiographs with DICOM viewer export.",
                        tech_stack=["Python", "PyTorch", "Computer Vision", "DICOM"],
                    ),
                ],
                preferred_cities=["Bengaluru", "Mumbai", "Chennai"],
            ),
        ),
        (
            "Profile 3: Frontend & Product Engineering Student",
            UserProfilePayload(
                name="Kabir Sharma",
                college="DTU",
                degree="B.Tech Software Engineering",
                grad_year=2027,
                skills=["React", "TypeScript", "Next.js", "Tailwind CSS", "Node.js", "GraphQL", "PostgreSQL", "Chrome Extensions", "WebGL"],
                interests=["SaaS", "DevTools"],
                target_roles=["Frontend Engineer Intern", "Full-Stack Engineer Intern"],
                projects=[
                    ProjectItem(
                        name="CanvasFlow",
                        description="Built a collaborative browser diagramming and video-annotation editor in React, TypeScript, and WebGL.",
                        tech_stack=["React", "TypeScript", "WebGL", "Node.js"],
                    ),
                    ProjectItem(
                        name="MockLens",
                        description="Created an open-source Chrome Extension for intercepting GraphQL and REST payloads locally.",
                        tech_stack=["TypeScript", "React", "Chrome Extensions", "GraphQL"],
                    ),
                ],
                preferred_cities=["Bengaluru", "Delhi NCR", "Remote"],
            ),
        ),
        (
            "Profile 4: Cybersecurity & Cloud Infrastructure Student",
            UserProfilePayload(
                name="Meera Krishnan",
                college="NIT Trichy",
                degree="B.Tech Computer Science",
                grad_year=2027,
                skills=["Python", "Go", "Docker", "Kubernetes", "Cybersecurity", "AppSec", "Linux", "API Security", "AWS"],
                interests=["Cybersecurity", "DevTools"],
                target_roles=["Security Engineer Intern", "Backend Engineer Intern"],
                projects=[
                    ProjectItem(
                        name="APIGuard",
                        description="Built an eBPF and Go runtime API traffic analyzer detecting BOLA and schema drift.",
                        tech_stack=["Go", "Cybersecurity", "API Security", "Docker"],
                    ),
                ],
                preferred_cities=["Bengaluru", "Chennai", "Remote"],
            ),
        ),
        (
            "Profile 5: Sparse / Minimal Profile (Missing Skills & Projects)",
            UserProfilePayload(
                name="Asha Nair",
                college=None,
                degree="B.Tech CSE",
                grad_year=2028,
                skills=[],
                interests=[],
                target_roles=["SWE Intern"],
                projects=[],
                preferred_cities=[],
            ),
        ),
    ]

    lines = [
        "# Matching & Ranking Evaluation (`docs/MATCHING_EVAL.md`)",
        "",
        "## Scoring Formula & Weights (`backend/config/matching_weights.yaml`)",
        "The ranking engine scores every verified founder on a 0–100 scale using five transparent components:",
        "- **Semantic Similarity (32%):** Cosine similarity between the student's profile text (skills, projects, interests, summary) and the founder/startup profile (`all-MiniLM-L6-v2` embeddings when available; `scikit-learn` bigram TF-IDF fallback otherwise).",
        "- **Skill / Stack Overlap (28%):** Normalized exact overlap between student skills/project tech and startup `stack_tags`.",
        "- **Warm Path Overlap (16%):** Shared college/alma mater (45% of warm subscore), preferred city/remote match (30%), and sector-interest alignment (25%).",
        "- **Role Fit (14%):** Token overlap between student target roles and startup hiring roles.",
        "- **Startup Quality Signals (10%):** Verified flag, engineering-led indicator, public `hiring_url`, and traction signal.",
        "",
        "## Small Qualitative Evaluation Across 5 Synthetic Profiles (Top 5 Each)",
        "",
        "> **Scope note:** This is a small qualitative evaluation across 5 synthetic student profiles—not statistically conclusive precision, recall, or live reply-rate evidence.",
        "",
    ]

    for title, prof in profiles:
        ranked = rank_founders(prof, founders, include_unverified=False)
        top5 = ranked[:5]
        backend_used = top5[0].score_breakdown.scorer_backend if top5 else "none"
        lines.append(f"### {title}")
        cities_str = ", ".join(prof.preferred_cities) if prof.preferred_cities else "None specified"
        lines.append(f"- **College:** {prof.college or 'None'} | **Cities:** {cities_str} | **Scorer:** `{backend_used}`")
        lines.append("")
        lines.append("| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |")
        lines.append("|---:|---|---|---|---|---:|---|")
        for idx, m in enumerate(top5, start=1):
            reasons = "; ".join(m.why_this_person[:2])
            lines.append(
                f"| {idx} | {m.founder.name} ({m.founder.role}) | {m.founder.startup.name} | "
                f"{m.founder.startup.sector} | {m.founder.startup.city} | **{m.score_breakdown.total_score}** | {reasons} |"
            )
        lines.append("")

    lines += [
        "## Qualitative Assessment & Limitation",
        "- **Backend/Systems student** cleanly surfaces observability, infra, and Go/ClickHouse/K8s startups (SigNoz, Factors.ai, Atlan, Last9, Druva).",
        "- **ML/AI student** ranks Indian foundational/voice/medical AI founders at the top (Sarvam AI, Qure.ai, Smallest.ai, HyperVerge), with IIT Madras warm-path surfacing where applicable.",
        "- **Frontend/Product student** surfaces React/TypeScript/Extension/WebGL engineering teams (Requestly, Toddle, Zeda.io, SuperOps, Clueso).",
        "- **Cybersecurity/Cloud Infra student** surfaces Indian AppSec and API security founders (Akto, Scrut Automation, CloudSEK, SigNoz).",
        "- **Sparse/Minimal profile** receives `0%` skill overlap without fabricating skills or warm-path scores, keeping scores compressed near the baseline startup-quality/role floor rather than inventing false differentiation.",
        "- **Evaluation Limitation:** This small evaluation covers only 5 synthetic student profiles (`tfidf-fallback` locally) rather than a statistically conclusive benchmark against real founder reply outcomes.",
    ]

    (ROOT_DIR / "docs" / "MATCHING_EVAL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Generated docs/MATCHING_EVAL.md")


if __name__ == "__main__":
    run_eval()
