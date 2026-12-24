# AI Course Recommendation & Skill Gap Agent

## Team
- Muhammad Waqas — 24014119-194 (Branch: `muhammad-194`, GitHub: `https://github.com/waqasali601928`)
- Member 002 — Roll No. `002` (Branch `ahmad-002` , GitHub: `https://github.com/24814119-002`)
- Member 161 — Roll No. `161`

## Idea
An interactive AI agent that helps university students pick courses, spot missing prerequisites and skill gaps, and generate a study plan from a local catalog and registration records.

## Agent Design
- **Perceive:** Reads `courses_catalog.csv`, SQLite registration state (`registration.db`), and student goals/query input.
- **Decide:** Filters prerequisites, scores courses against target skills and remaining credits, and flags skill gaps using deterministic logic plus optional retrieval/LLM ranking.
- **Act:** Outputs ranked course recommendations, a skill-gap summary, and a saved plan/report locally.

```mermaid
flowchart TD
    A[User Input & Goal] --> B[Perceive: Catalog CSV + SQLite DB]
    B --> C[Decide: Prereq Check, Skill Scoring & Gap Analysis]
    C --> D{Enough Credits & Prereqs?}
    D -- Yes --> E[Act: Ranked Plan & Report]
    D -- No --> F[Act: Suggest Bridge Courses & Warnings]
