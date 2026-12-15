from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import HTTPException
from pydantic import ValidationError

from api import GenerateRequest, GenerateResponse, generate_content
from config import DEFAULT_MODEL, TONES

app = FastAPI(title="CrewAI Content Studio API", version="1.0.0")
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def _template_context(request: Request, defaults: dict, errors: list[str] | None = None):
    return {
        "request": request,
        "tones": TONES,
        "defaults": defaults,
        "errors": errors,
    }


@app.get("/", name="index")
async def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        _template_context(
            request,
            {
                "model": DEFAULT_MODEL,
                "topic": "",
                "audience": "General readers",
                "tone": "Informative",
                "word_count": 1000,
            },
        ),
    )


@app.post("/generate", name="render_generate")
async def render_generate(
    request: Request,
    model: str = Form(...),
    topic: str = Form(...),
    audience: str = Form(...),
    tone: str = Form(...),
    word_count: int = Form(...),
):
    defaults = {
        "model": model.strip(),
        "topic": topic.strip(),
        "audience": audience.strip(),
        "tone": tone,
        "word_count": word_count,
    }

    try:
        payload = GenerateRequest(
            model=defaults["model"],
            topic=defaults["topic"],
            audience=defaults["audience"],
            tone=defaults["tone"],
            word_count=defaults["word_count"],
        )
    except ValidationError as exc:
        errors = [
            error["msg"].removeprefix("Value error, ")
            for error in exc.errors()
        ]
        return templates.TemplateResponse(
            request,
            "index.html",
            _template_context(request, defaults, errors),
            status_code=400,
        )

    try:
        result = await generate_content(payload)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            _template_context(request, defaults, [str(exc.detail)]),
            status_code=exc.status_code,
        )

    context = _template_context(request, defaults)
    context["result"] = result.model_dump()
    context["success"] = True
    return templates.TemplateResponse(request, "index.html", context)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    return await generate_content(request)
