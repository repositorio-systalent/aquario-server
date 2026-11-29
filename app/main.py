from fastapi import FastAPI
from app.controllers import comando_controller, ingest_controller, painel_controller

app = FastAPI(title="Aquario Auto - Gateway & Painel MVC", version="1.0.0")

app.include_router(ingest_controller.router)
app.include_router(painel_controller.router)
app.include_router(comando_controller.router)


@app.get("/health", tags=["Sistema"])
def healthcheck():
    return {"status": "ok"}