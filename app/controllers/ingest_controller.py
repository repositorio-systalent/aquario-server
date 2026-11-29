from fastapi import APIRouter, Depends
from app.core.security import exigir_rede_local
from app.models.schemas import EventoIn, TelemetriaIn
from app.repositories.aquario_repository import AquarioRepository

router = APIRouter(prefix="/api/ingest", tags=["Ingestão ESP32"], dependencies=[Depends(exigir_rede_local)])


@router.post("/telemetria")
def receber_telemetria(dados: TelemetriaIn):
    AquarioRepository.inserir_telemetria(dados.model_dump())
    return {"ok": True}


@router.post("/evento")
def receber_evento(evento: EventoIn):
    AquarioRepository.inserir_evento(evento.tipo, evento.data_hora, evento.detalhe)
    return {"ok": True}