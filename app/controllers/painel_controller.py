from pathlib import Path
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from app.core.security import exigir_autenticacao
from app.repositories.aquario_repository import AquarioRepository

router = APIRouter(tags=["Painel Web"], dependencies=[Depends(exigir_autenticacao)])
VIEW_PATH = Path(__file__).resolve().parent.parent / "views" / "static" / "index.html"


@router.get("/")
def pagina_inicial():
    return FileResponse(VIEW_PATH)


@router.get("/api/dashboard")
def dados_dashboard():
    return AquarioRepository.obter_resumo_dashboard()