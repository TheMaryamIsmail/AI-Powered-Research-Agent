import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_python_files_parse():
    for path in ROOT.glob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"))

def test_crew_has_five_agents_and_sequential_process():
    source = (ROOT / "crew.py").read_text(encoding="utf-8")
    for role in [
        "Senior Research Analyst",
        "Content Strategist",
        "Expert Content Writer",
        "Senior Editorial Reviewer",
        "Content Report Analyst",
    ]:
        assert role in source
    assert "Process.sequential" in source

def test_environment_example_exists():
    env = (ROOT / "env.example").read_text(encoding="utf-8")
    assert "GEMINI_API_KEY=" in env
    assert "GEMINI_MODEL=" in env


def test_app_uses_fastapi_jinja_and_has_no_streamlit():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "Jinja2Templates" in source
    assert "FastAPI" in source
    assert "streamlit" not in source.lower()
    assert "flask" not in source.lower()


def test_index_renders_jinja_template():
    from fastapi.testclient import TestClient
    from main import app

    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert b"CrewAI Content Studio" in response.content
    assert b"/static/styles.css" in response.content


def test_jinja_generate_renders_content(monkeypatch):
    from fastapi.testclient import TestClient
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        main,
        "generate_content",
        lambda request: _async_result(request),
    )

    response = TestClient(main.app).post(
        "/generate",
        data={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": "1000",
        },
    )

    assert response.status_code == 200
    assert b"Your content package is ready." in response.content
    assert b"# Article" in response.content


def _async_result(request):
    from api import GenerateResponse

    async def result():
        return GenerateResponse(
            article="# Article",
            research="# Research",
            outline="# Outline",
            review="# Review",
            report="# Report",
        )

    return result()


def test_fastapi_health_endpoint():
    from fastapi.testclient import TestClient
    from main import app

    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_fastapi_generate_endpoint(monkeypatch):
    from fastapi.testclient import TestClient
    import api
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        api,
        "run_content_crew",
        lambda *args: {
            "article": "# Article",
            "research": "# Research",
            "outline": "# Outline",
            "review": "# Review",
            "report": "# Report",
        },
    )

    response = TestClient(main.app).post(
        "/api/generate",
        json={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": 1000,
        },
    )

    assert response.status_code == 200
    assert response.json()["article"] == "# Article"


def test_fastapi_reports_invalid_gemini_key(monkeypatch):
    from fastapi.testclient import TestClient
    import api
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def reject_key(*args):
        error = RuntimeError("Invalid API Key")
        error.status_code = 401
        raise error

    monkeypatch.setattr(api, "run_content_crew", reject_key)

    response = TestClient(main.app).post(
        "/api/generate",
        json={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": 1000,
        },
    )

    assert response.status_code == 401
    assert "Gemini rejected the API key" in response.json()["detail"]


def test_fastapi_reports_gemini_rate_limit(monkeypatch):
    from fastapi.testclient import TestClient
    import api
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def reject_request(*args):
        error = RuntimeError("RateLimitError")
        error.status_code = 429
        raise error

    monkeypatch.setattr(api, "run_content_crew", reject_request)

    response = TestClient(main.app).post(
        "/api/generate",
        json={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": 1000,
        },
    )

    assert response.status_code == 429
    assert "Gemini rate limit reached" in response.json()["detail"]


def test_fastapi_retries_gemini_rate_limit(monkeypatch):
    from fastapi.testclient import TestClient
    import api
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = []

    def run_once(*args):
        calls.append(args)
        if len(calls) == 1:
            error = RuntimeError("RateLimitError: try again in 8.175s")
            error.status_code = 429
            raise error
        return {
            "article": "# Article",
            "research": "# Research",
            "outline": "# Outline",
            "review": "# Review",
            "report": "# Report",
        }

    wait_seconds = []

    async def skip_wait(seconds):
        wait_seconds.append(seconds)
        return None

    monkeypatch.setattr(api, "run_content_crew", run_once)
    monkeypatch.setattr(api.asyncio, "sleep", skip_wait)

    response = TestClient(main.app).post(
        "/api/generate",
        json={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": 1000,
        },
    )

    assert response.status_code == 200
    assert len(calls) == 2
    assert wait_seconds == [11]


def test_fastapi_reports_gemini_unavailable(monkeypatch):
    from fastapi.testclient import TestClient
    import api
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def unavailable(*args):
        error = RuntimeError("503 UNAVAILABLE")
        error.status_code = 503
        raise error

    monkeypatch.setattr(api, "run_content_crew", unavailable)

    response = TestClient(main.app).post(
        "/api/generate",
        json={
            "model": "gemini/gemini-3.5-flash",
            "topic": "AI in healthcare",
            "audience": "General readers",
            "tone": "Informative",
            "word_count": 1000,
        },
    )

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
