Hey there, thanks for considering reading my learning log.

Readme - This readme is an overview of this repository.

Started - 5 August 2026 

Goal - Become a Backend GenAI/AI Application Engineer. 

Focus - Backend GenAI application engineering (Python, FastAPI, PostgreSQL, RAG, AI agents, and observability). Backend and AI systems are already a wide scope to build properly. Rather than stretching across full-stack, I focus on building solid, job-ready fundamentals in the backend and AI layer so I can enter the industry and expand my stack with real-world experience. When a live project needs a user interface, I keep it minimal or use AI assistance so my own engineering effort stays on the backend and AI logic.

Roadmap - I created this roadmap by comparing multiple GenAI and AI engineering roadmaps, identifying the parts that were most relevant to my goals, and then selecting and combining the parts I wanted to follow. I used AI to help with the comparison and refinement.

The roadmap defines the overall sequence and core scope. Within each topic, relevant additional subtopics are covered if they are useful to the learning path, without unnecessary deep dives.

Also this roadmap is my initial baseline, not a rigid checklist.
As I move through phases, I update tools, libraries and project boundaries to match current backend and GenAI practices and I'll update the PDF once right before I start applying for roles.


Learning-log md - 

learning-log md records my learning journey across phases, including the topics covered, key takeaways, and difficulties faced.

How I Study -

Basically, I give the subtopics mentioned in the roadmap to AI and ask AI to teach me. About the extra subtopics AI introduces, I check whether they are relevant or not and then decide whether to study them or not. I also consider YouTube videos if I feel I didn't understand something properly from AI.

Repository Structure -

Isolated projects (`projects/`): Each phase project is self-contained with its own `pyproject.toml`, `uv.lock`, `.python-version`, tests, and docs (`README.md`, `SCHEMA.md`, `DESIGN_DECISIONS.md`).

Root CI (`.github/workflows/`): Each project has its own GitHub Actions workflow with path filters so CI only runs when that project's files change.

Git workflow (Phase 2+): Features are built on milestone branches and squash-merged into `main` once tests and CI pass.

Projects - 

- **[Month 1: Retail Sales Data Processing CLI](projects/month-1-project/README.md)** — CSV validation and cleaning (`pandas`), transactional PostgreSQL 18.6 `COPY` loading (`psycopg` 3), SQL summary reports, CSV vs. Binary benchmarks, `mypy`, and `pytest` with GitHub Actions CI.

Note -

When I started, I didn't have much knowledge about how to structure the journey, so I just added screenshots of what I studied and also wrote some things down without a fixed format. You'll see this style from 5 August 2026 to 21 September 2026. From 22 September onward, I started improving it by adding key takeaways and difficulties to make it more structured. I also decided that instead of waiting until the end to publish everything on GitHub, I would publish it now and keep committing what I study each day.

Starting in Phase 2, I switched from daily study screenshots to plain-text, topic-based summaries to keep the log easier to read, search, and maintain.