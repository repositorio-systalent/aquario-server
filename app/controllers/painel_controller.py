from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from app.core.security import exigir_autenticacao
from app.models.schemas import DispositivoUpdateIn
from app.repositories.aquario_repository import AquarioRepository

router = APIRouter(tags=["Painel Web"], dependencies=[Depends(exigir_autenticacao)])
STATIC_INDEX = Path(__file__).resolve().parent.parent / "views" / "static" / "index.html"


@router.get("/", response_class=HTMLResponse)
def pagina_principal():
    return STATIC_INDEX.read_text(encoding="utf-8")


@router.get("/api/dashboard")
def dados_dashboard(
    device_id: Optional[str] = Query(default=None),
    data_inicio: Optional[str] = Query(default=None),
    data_fim: Optional[str] = Query(default=None),
):
    return AquarioRepository.obter_resumo_dashboard(
        device_id=device_id,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )


@router.put("/api/dispositivos/{device_id}")
def atualizar_dispositivo(device_id: str, dados: DispositivoUpdateIn):
    if not AquarioRepository.obter_dispositivo(device_id):
        raise HTTPException(status_code=404, detail="Dispositivo nao encontrado")
    AquarioRepository.atualizar_dispositivo(device_id, dados.nome, dados.ip_local)
    return {"ok": True}


@router.delete("/api/dispositivos/{device_id}")
def excluir_dispositivo(device_id: str):
    if not AquarioRepository.excluir_dispositivo(device_id):
        raise HTTPException(status_code=404, detail="Dispositivo nao encontrado")
    return {"ok": True}
