from fastapi import APIRouter, HTTPException, Request
from app.models.schemas import BackupConfigIn, EventoIn, TelemetriaIn
from app.repositories.aquario_repository import AquarioRepository

router = APIRouter(prefix="/api/ingest", tags=["Ingestão ESP32"])


@router.post("/telemetria")
def receber_telemetria(payload: TelemetriaIn, request: Request):
    ip_origem = request.client.host if request.client else None
    AquarioRepository.upsert_telemetria(payload.model_dump(), ip_origem=ip_origem)
    return {"ok": True}


@router.post("/evento")
def receber_evento(payload: EventoIn, request: Request):
    ip_origem = request.client.host if request.client else None
    AquarioRepository.registrar_ou_atualizar_dispositivo(payload.device_id, ip_local=ip_origem)
    AquarioRepository.inserir_evento(payload.device_id, payload.tipo, payload.data_hora, payload.detalhe)
    return {"ok": True}


@router.post("/backup")
def receber_backup_config(payload: BackupConfigIn, request: Request):
    ip_origem = request.client.host if request.client else None
    AquarioRepository.upsert_backup_configuracao(payload.device_id, payload.config_json, ip_origem=ip_origem)
    return {"ok": True}


@router.get("/backup/{device_id}")
def consultar_backup_config(device_id: str):
    backup = AquarioRepository.obter_backup_configuracao(device_id)
    if not backup:
        raise HTTPException(status_code=404, detail="Backup de configuracao nao encontrado para este dispositivo")
    return backup
