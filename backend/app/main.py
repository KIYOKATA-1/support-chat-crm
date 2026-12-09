from fastapi import FastAPI

app = FastAPI(title="Support Chat API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}