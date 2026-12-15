# CrewAI Content Research & Generation Platform

A FastAPI application with HTML, CSS, JavaScript, and Jinja templates where a team of CrewAI agents collaborates to research a topic, create an outline, write an article, review it, and generate a final report.

## Agent workflow

1. **Research Agent** — creates a structured research brief and collects source URLs.
2. **Content Strategist** — creates a reader-focused outline.
3. **Writer Agent** — drafts the article using the research and outline.
4. **Editorial Reviewer** — scores the draft, flags unsupported claims, and produces a revised article.
5. **Report Agent** — creates the final project report.

The workflow runs sequentially so each agent can use the previous agents' outputs.

## Requirements

- Python 3.10–3.13 (use a version supported by the CrewAI release you install)
- An API key for the configured LLM provider
- Internet access for model calls and any research performed by the model

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `env.example` to `.env`, then add your API key:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini/gemini-3.5-flash
```

Run the FastAPI app:

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:5000.

The Jinja UI is served at `/`, and the FastAPI endpoints are available at `/api/health`
and `/api/generate`. Interactive API documentation is available at `/docs`.

## Important research limitations

This starter project uses an LLM-driven research task, not a guaranteed live search index. The model may produce incomplete, outdated, or incorrect references. Verify important claims and source URLs independently before publishing. For production, connect a search provider or trusted retrieval system and require source-level evidence.

## Tests

```bash
pip install pytest
pytest
```

## CI/CD

GitHub Actions runs syntax checks and tests on pushes and pull requests. A separate deployment workflow runs only after a maintainer manually approves the deployment environment named `production`.

To enable deployment:
1. Push this project to a GitHub repository.
2. In **Settings → Environments**, create an environment named `production`.
3. Add required reviewers to that environment.
4. Add repository secret `DEPLOY_HOST`, `DEPLOY_USER`, and `DEPLOY_SSH_KEY`.
5. Configure the destination server with Python, Git, and the app's runtime dependencies.
6. Adjust the deploy script in `.github/workflows/deploy.yml` to match your hosting setup.

The included deploy workflow is an SSH-based example. It is not active until the secrets and environment are configured.

## Project structure

```text
.
├── app.py
├── api.py
├── main.py
├── config.py
├── crew.py
├── requirements.txt
├── static/
│   ├── app.js
│   └── styles.css
├── templates/
│   └── index.html
├── env.example
├── tests/
│   └── test_project.py
└── .github/
    └── workflows/
        ├── ci.yml
        └── deploy.yml
```

## Production hardening ideas

- Add a dedicated web-search tool (Tavily, Serper, or an approved provider).
- Store source metadata and retrieved excerpts for traceability.
- Add user authentication, rate limits, and usage monitoring.
- Persist jobs and outputs in a database.
- Add human approval before publishing generated content.
- Pin and regularly update dependencies; manage secrets in the hosting platform.
