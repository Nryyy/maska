"""Thin stateless HTTP wrapper: the client holds the mapping, the server keeps nothing.

Texts and mappings are never logged: there is no request logging middleware, the
uvicorn access log has only method, path and status, and validation errors are
returned without the offending input.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable, Iterable
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from maska import __version__
from maska.languages import (
    DEFAULT_LANGUAGE,
    MissingLanguageDependencies,
    UnsupportedLanguageError,
    available_languages,
    normalize,
)
from maska.masker import Masker
from maska.recognizers import SpacyNerRecognizer

MAX_TEXT = int(os.environ.get("MASKA_MAX_TEXT", "200000"))
MAX_MAPPING = 10_000  # entries
# Languages to load at startup (comma-separated); others load on first request.
PRELOAD = [c for c in os.environ.get("MASKA_PRELOAD", DEFAULT_LANGUAGE).split(",") if c.strip()]


class MaskRequest(BaseModel):
    text: str = Field(max_length=MAX_TEXT)
    lang: str = Field(DEFAULT_LANGUAGE, max_length=16, description="ISO 639-1 code")
    mapping: dict[str, str] | None = Field(None, max_length=MAX_MAPPING)


class EntityOut(BaseModel):
    start: int
    end: int
    type: str
    score: float
    label: str


class MaskResponse(BaseModel):
    text: str
    mapping: dict[str, str]
    entities: list[EntityOut]
    lang: str


class UnmaskRequest(BaseModel):
    text: str = Field(max_length=MAX_TEXT)
    mapping: dict[str, str]


class UnmaskResponse(BaseModel):
    text: str
    unknown_labels: list[str]


def create_app(
    masker_factory: Callable[[str], Masker] = lambda lang: Masker(lang=lang),
    preload: Iterable[str] = PRELOAD,
) -> FastAPI:
    """masker_factory builds the Masker for a language code; each is built once."""
    maskers: dict[str, Masker] = {}
    lock = threading.Lock()

    def get_masker(lang: str) -> Masker:
        key = normalize(lang)
        if key in maskers:
            return maskers[key]
        with lock:
            if key not in maskers:
                try:
                    m = masker_factory(key)
                except UnsupportedLanguageError as e:
                    raise HTTPException(422, str(e)) from None
                except MissingLanguageDependencies as e:
                    raise HTTPException(501, str(e)) from None
                m.find(m.language.sample or "warm-up")  # load models before real requests
                maskers[key] = m
        return maskers[key]

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        for lang in preload:
            get_masker(lang)
        yield

    app = FastAPI(title="maska", version=__version__, lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI echoes the invalid input by default; it may contain personal data.
        detail = [
            {"loc": e["loc"][:2], "msg": e.get("msg"), "type": e.get("type")} for e in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.get("/health")
    def health() -> dict[str, object]:
        loaded = {
            code: {"ner": any(isinstance(r, SpacyNerRecognizer) for r in m.recognizers)}
            for code, m in maskers.items()
        }
        return {
            "status": "ok",
            "version": __version__,
            "languages": available_languages(),
            "loaded": loaded,
        }

    @app.post("/mask", response_model=MaskResponse)
    def mask(req: MaskRequest) -> MaskResponse:
        masker = get_masker(req.lang)
        try:
            session = masker.session(req.mapping)
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        result = session.mask(req.text)
        return MaskResponse(
            text=result.text,
            mapping=result.mapping,
            entities=[
                EntityOut(start=e.start, end=e.end, type=e.type, score=e.score, label=lb)
                for e, lb in zip(result.entities, result.labels, strict=True)
            ],
            lang=result.lang,
        )

    @app.post("/unmask", response_model=UnmaskResponse)
    def unmask(req: UnmaskRequest) -> UnmaskResponse:
        result = Masker.unmask(req.text, req.mapping)
        return UnmaskResponse(text=result.text, unknown_labels=result.unknown_labels)

    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        "maska.api:app",
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8000")),
        log_level=os.environ.get("LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    main()
