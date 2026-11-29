from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from app.core.security import exigir_autenticacao
from app.models.schemas import ConfigNivelIn, ConfigTempIn, ConfigTpaIn
from app.services.esp32_service import Esp32Service

router = APIRouter(prefix="/api/esp", tags=["Comandos ESP32"], dependencies=[Depends(exigir_autenticacao)])


@router.post("/poll")
async def atualizar_agora():
    try:
        status_esp = await Esp32Service.consultar_status_ao_vivo()
        return {"ok": True, "status": status_esp}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"ESP32 indisponivel na rede local: {exc}")


@router.post("/config/tpa")
async def salvar_config_tpa(cfg: ConfigTpaIn):
    form_payload = {
        "periodicidade": str(cfg.periodicidade),
        "hora1": cfg.hora1,
        "hora2": cfg.hora2,
        "aq_max": str(cfg.aq_max),
        "aq_min": str(cfg.aq_min),
        "res_max": str(cfg.res_max),
        "res_min": str(cfg.res_min),
        "res_vol": str(cfg.res_vol),
        "res_crit": str(cfg.res_crit),
        "t_dreno": str(cfg.t_dreno),
        "t_enche": str(cfg.t_enche),
        "t_pausa": str(cfg.t_pausa),
        "t_estab": str(cfg.t_estab),
        "tol_estab": str(cfg.tol_estab),
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_formulario("api/config_tpa", form_payload)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao TPA no ESP32: {exc}")


@router.post("/config/nivel")
async def salvar_config_nivel(cfg: ConfigNivelIn):
    form_payload = {
        "ativo": "1" if cfg.ativo else "0",
        "hora": cfg.hora,
        "tolerancia_mm": str(cfg.tolerancia_mm),
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_formulario("api/config_nivel", form_payload)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao de nivel no ESP32: {exc}")


@router.post("/config/temp")
async def salvar_config_temp(cfg: ConfigTempIn):
    if cfg.min_liga >= cfg.min_desliga or cfg.max_desliga >= cfg.max_liga:
        raise HTTPException(
            status_code=400,
            detail="Histerese invalida: min_liga deve ser menor que min_desliga, e max_desliga menor que max_liga.",
        )

    form_payload = {
        "ativo": "1" if cfg.ativo else "0",
        "min_liga": str(cfg.min_liga),
        "min_desliga": str(cfg.min_desliga),
        "max_liga": str(cfg.max_liga),
        "max_desliga": str(cfg.max_desliga),
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_formulario("api/config_temp", form_payload)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao termica no ESP32: {exc}")


@router.post("/comando/{rota:path}")
async def proxy_comando(rota: str, request: Request):
    body = await request.body()
    content_type = request.headers.get("content-type")
    try:
        status_code, ok, texto = await Esp32Service.enviar_comando(
            rota=rota,
            body=body,
            query_params=dict(request.query_params),
            content_type=content_type,
        )
        return JSONResponse(status_code=status_code, content={"ok": ok, "resposta": texto})
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao comunicar com ESP32: {exc}")