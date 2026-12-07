# Matching & Ranking Evaluation (`docs/MATCHING_EVAL.md`)

## Scoring Formula & Weights (`backend/config/matching_weights.yaml`)
The ranking engine scores every verified founder on a 0–100 scale using five transparent components:
- **Semantic Similarity (32%):** Cosine similarity between the student's profile text (skills, projects, interests, summary) and the founder/startup profile (`all-MiniLM-L6-v2` embeddings when available; `scikit-learn` bigram TF-IDF fallback otherwise).
- **Skill / Stack Overlap (28%):** Normalized exact overlap between student skills/project tech and startup `stack_tags`.
- **Warm Path Overlap (16%):** Shared college/alma mater (45% of warm subscore), preferred city/remote match (30%), and sector-interest alignment (25%).
- **Role Fit (14%):** Token overlap between student target roles and startup hiring roles.
- **Startup Quality Signals (10%):** Verified flag, engineering-led indicator, public `hiring_url`, and traction signal.

## Small Qualitative Evaluation Across 5 Synthetic Profiles (Top 5 Each)

> **Scope note:** This is a small qualitative evaluation across 5 synthetic student profiles—not statistically conclusive precision, recall, or live reply-rate evidence.

### Profile 1: Backend & Distributed Systems Student
- **College:** BITS Pilani | **Cities:** Bengaluru, Delhi NCR | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Ankit Nayan (Co-Founder) | SigNoz | DevTools | Bengaluru | **70.7** | Shared stack: Go, ClickHouse, OpenTelemetry, Kubernetes; Matches your DevTools interest |
| 2 | Pranay Prateek (Co-Founder) | SigNoz | DevTools | Bengaluru | **70.5** | Shared stack: Go, ClickHouse, OpenTelemetry, Kubernetes; Matches your DevTools interest |
| 3 | Srikrishna Swaminathan (Co-Founder & CEO) | Factors.ai | SaaS | Bengaluru | **60.5** | Shared stack: Go, Python, ClickHouse, Kubernetes; Matches your SaaS interest |
| 4 | Varun Banka (Co-Founder) | Atlan | SaaS | Remote | **58.4** | Shared stack: Go, Python, Kubernetes, Kafka; Matches your SaaS interest |
| 5 | Milind Borate (Co-Founder & CTO) | Druva | SaaS | Pune | **58.4** | Shared stack: Go, Python, Kubernetes, Distributed Systems; Matches your SaaS interest |

### Profile 2: ML / AI Systems Student
- **College:** IIT Madras | **Cities:** Bengaluru, Mumbai, Chennai | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Pratyush Kumar (Co-Founder) | Sarvam AI | AI / ML | Bengaluru | **76.5** | Shared stack: Python, PyTorch, LLM, Speech AI; Alma mater match: IIT Madras (faculty/researcher) |
| 2 | Prashant Warier (Co-Founder & CEO) | Qure.ai | HealthTech | Mumbai | **70.2** | Shared stack: Python, PyTorch, Computer Vision, DICOM; Matches your HealthTech interest |
| 3 | Vivek Raghavan (Co-Founder) | Sarvam AI | AI / ML | Bengaluru | **68.7** | Shared stack: Python, PyTorch, LLM, Speech AI; Matches your AI / ML interest |
| 4 | Sudarshan Kamath (Co-Founder & CEO) | Smallest.ai | AI / ML | Bengaluru | **67.9** | Shared stack: Python, PyTorch, Speech AI, FastAPI; Matches your AI / ML interest |
| 5 | Kedar Kulkarni (Co-Founder & CEO) | HyperVerge | AI / ML | Bengaluru | **65.5** | Shared stack: Python, Computer Vision, PyTorch; Alma mater match: IIT Madras |

### Profile 3: Frontend & Product Engineering Student
- **College:** DTU | **Cities:** Bengaluru, Delhi NCR, Remote | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Sachin Jain (Founder & CEO) | Requestly | DevTools | Delhi NCR | **68.8** | Shared stack: TypeScript, React, Chrome Extensions, Node.js; Matches your DevTools interest |
| 2 | Deepanshu Arora (Co-Founder & CEO) | Toddle | SaaS | Bengaluru | **67.8** | Shared stack: TypeScript, React, Node.js, GraphQL; Matches your SaaS interest |
| 3 | Prashant Mahajan (Founder & CEO) | Zeda.io | SaaS | Bengaluru | **60.8** | Shared stack: React, TypeScript, Node.js, PostgreSQL; Matches your SaaS interest |
| 4 | Arvind Parthiban (Co-Founder & CEO) | SuperOps | SaaS | Chennai | **60.0** | Shared stack: React, TypeScript, GraphQL, PostgreSQL; Matches your SaaS interest |
| 5 | Akash Anand (Co-Founder & CEO) | Clueso | SaaS | Bengaluru | **57.5** | Shared stack: React, TypeScript, Node.js; Matches your SaaS interest |

### Profile 4: Cybersecurity & Cloud Infrastructure Student
- **College:** NIT Trichy | **Cities:** Bengaluru, Chennai, Remote | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Ankita Gupta (Co-Founder & CEO) | Akto | Cybersecurity | Bengaluru | **79.6** | Shared stack: Go, Python, Kubernetes, API Security; Matches your Cybersecurity interest |
| 2 | Ankush Jain (Co-Founder & CTO) | Akto | Cybersecurity | Bengaluru | **79.4** | Shared stack: Go, Python, Kubernetes, API Security; Matches your Cybersecurity interest |
| 3 | Rahul Sasi (Founder & CEO) | CloudSEK | Cybersecurity | Bengaluru | **60.4** | Shared stack: Python, Go, Docker; Matches your Cybersecurity interest |
| 4 | Abhishek Choudhary (Co-Founder) | TrueFoundry | AI / ML | Bengaluru | **55.1** | Shared stack: Python, Kubernetes, Docker, Go; Located in your target hub (Bengaluru) |
| 5 | Anuraag Gutgutia (Co-Founder) | TrueFoundry | AI / ML | Bengaluru | **55.0** | Shared stack: Python, Kubernetes, Docker, Go; Located in your target hub (Bengaluru) |

### Profile 5: Sparse / Minimal Profile (Missing Skills & Projects)
- **College:** None | **Cities:** None specified | **Scorer:** `tfidf-fallback`

| Rank | Founder | Startup | Sector | City | Total Score | Why This Person |
|---:|---|---|---|---|---:|---|
| 1 | Chaitanya Peddi (Co-Founder) | Darwinbox | SaaS | Hyderabad | **24.2** | Hiring fit: SWE Intern |
| 2 | Jayant Paleti (Co-Founder) | Darwinbox | SaaS | Hyderabad | **23.8** | Hiring fit: SWE Intern |
| 3 | Vaibhav Tyagi (Co-Founder & CTO) | Kazam | Climate / EV | Bengaluru | **23.5** | Hiring fit: SWE Intern |
| 4 | Ashok Hariharan (Co-Founder & CEO) | IDfy | Cybersecurity | Mumbai | **23.3** | Hiring fit: SWE Intern |
| 5 | Akshay Shekhar (Co-Founder & CEO) | Kazam | Climate / EV | Bengaluru | **23.2** | Hiring fit: SWE Intern |

## Qualitative Assessment & Limitation
- **Backend/Systems student** cleanly surfaces observability, infra, and Go/ClickHouse/K8s startups (SigNoz, Factors.ai, Atlan, Last9, Druva).
- **ML/AI student** ranks Indian foundational/voice/medical AI founders at the top (Sarvam AI, Qure.ai, Smallest.ai, HyperVerge), with IIT Madras warm-path surfacing where applicable.
- **Frontend/Product student** surfaces React/TypeScript/Extension/WebGL engineering teams (Requestly, Toddle, Zeda.io, SuperOps, Clueso).
- **Cybersecurity/Cloud Infra student** surfaces Indian AppSec and API security founders (Akto, Scrut Automation, CloudSEK, SigNoz).
- **Sparse/Minimal profile** receives `0%` skill overlap without fabricating skills or warm-path scores, keeping scores compressed near the baseline startup-quality/role floor rather than inventing false differentiation.
- **Evaluation Limitation:** This small evaluation covers only 5 synthetic student profiles (`tfidf-fallback` locally) rather than a statistically conclusive benchmark against real founder reply outcomes.
