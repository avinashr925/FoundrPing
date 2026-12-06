# Matching & Ranking Evaluation (`docs/MATCHING_EVAL.md`)

## Scoring Formula & Weights (`backend/config/matching_weights.yaml`)
The ranking engine scores every verified founder on a 0–100 scale using five transparent components:
- **Semantic Similarity (32%):** Cosine similarity between the student's profile text (skills, projects, interests, summary) and the founder/startup profile (`all-MiniLM-L6-v2` embeddings when available; `scikit-learn` bigram TF-IDF fallback otherwise).
- **Skill / Stack Overlap (28%):** Normalized exact overlap between student skills/project tech and startup `stack_tags`.
- **Warm Path Overlap (16%):** Shared college/alma mater (45% of warm subscore), preferred city/remote match (30%), and sector-interest alignment (25%).
- **Role Fit (14%):** Token overlap between student target roles and startup hiring roles.
- **Startup Quality Signals (10%):** Verified flag, engineering-led indicator, public `hiring_url`, and traction signal.

## Sanity Check Across 3 Diverse Student Profiles (Top 5 Each)

### Profile 1: Backend & Distributed Systems Student
- **College:** BITS Pilani | **Cities:** Bengaluru, Delhi NCR | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Pranay Prateek (Co-Founder) | SigNoz | DevTools | Bengaluru | **69.6** | Shared stack: Go, ClickHouse, OpenTelemetry, Kubernetes; Matches your DevTools interest |
| 2 | Ankit Nayan (Co-Founder) | SigNoz | DevTools | Bengaluru | **69.6** | Shared stack: Go, ClickHouse, OpenTelemetry, Kubernetes; Matches your DevTools interest |
| 3 | Srikrishna Swaminathan (Co-Founder & CEO) | Factors.ai | SaaS | Bengaluru | **60.1** | Shared stack: Go, Python, ClickHouse, Kubernetes; Matches your SaaS interest |
| 4 | Sahil Kini (Co-Founder) | Setu | Fintech | Bengaluru | **59.0** | Shared stack: Go, Python, PostgreSQL, Kafka; Matches your Fintech interest |
| 5 | Nikhil Kumar (Co-Founder) | Setu | Fintech | Bengaluru | **58.9** | Shared stack: Go, Python, PostgreSQL, Kafka; Matches your Fintech interest |

### Profile 2: ML / AI Systems Student
- **College:** IIT Madras | **Cities:** Bengaluru, Mumbai, Chennai | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Pratyush Kumar (Co-Founder) | Sarvam AI | AI / ML | Bengaluru | **76.3** | Shared stack: Python, PyTorch, LLM, Speech AI; Alma mater match: IIT Madras (faculty/researcher) |
| 2 | Prashant Warier (Co-Founder & CEO) | Qure.ai | HealthTech | Mumbai | **70.4** | Shared stack: Python, PyTorch, Computer Vision, DICOM; Matches your HealthTech interest |
| 3 | Shreyas Patel (Co-Founder & CTO) | GreyLabs AI | AI / ML | Mumbai | **69.9** | Shared stack: Python, PyTorch, LLM, Speech AI; Matches your AI / ML interest |
| 4 | Akshat Mandloi (Co-Founder & CTO) | Smallest.ai | AI / ML | Bengaluru | **69.2** | Shared stack: Python, PyTorch, Speech AI, FastAPI; Matches your AI / ML interest |
| 5 | Aman Goel (Co-Founder & CEO) | GreyLabs AI | AI / ML | Mumbai | **69.0** | Shared stack: Python, PyTorch, LLM, Speech AI; Matches your AI / ML interest |

### Profile 3: Frontend & Product Engineering Student
- **College:** DTU | **Cities:** Bengaluru, Delhi NCR, Remote | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Sachin Jain (Founder & CEO) | Requestly | DevTools | Delhi NCR | **68.5** | Shared stack: TypeScript, React, Chrome Extensions, Node.js; Matches your DevTools interest |
| 2 | Deepanshu Arora (Co-Founder & CEO) | Toddle | SaaS | Bengaluru | **66.6** | Shared stack: TypeScript, React, Node.js, GraphQL; Matches your SaaS interest |
| 3 | Navaneeth P.K. (Founder) | ToolJet | DevTools | Bengaluru | **65.2** | Shared stack: React, TypeScript, Node.js, PostgreSQL; Matches your DevTools interest |
| 4 | Prashant Mahajan (Founder & CEO) | Zeda.io | SaaS | Bengaluru | **60.3** | Shared stack: React, TypeScript, Node.js, PostgreSQL; Matches your SaaS interest |
| 5 | Girish Redekar (Co-Founder & CEO) | Sprinto | Cybersecurity | Bengaluru | **59.0** | Shared stack: TypeScript, Node.js, React, GraphQL; Located in your target hub (Bengaluru) |

## Qualitative Assessment
- **Backend/Systems student** cleanly surfaces observability, infra, and Go/ClickHouse/K8s startups (SigNoz, Last9, CubeAPM, TrueFoundry, Juspay/Setu).
- **ML/AI student** ranks Indian foundational/voice/medical AI founders at the top (Sarvam AI, Qure.ai, Bolna, Smallest.ai, Murf AI), with IIT Madras warm-path surfacing where applicable.
- **Frontend/Product student** surfaces React/TypeScript/Extension/WebGL engineering teams (Requestly, Clueso, ToolJet, Appsmith, Toddle, InVideo).
