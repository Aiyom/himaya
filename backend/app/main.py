from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(
        title="Himaya API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
