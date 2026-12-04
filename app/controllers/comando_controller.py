from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from app.core.security import exigir_autenticacao
from app.models.schemas import ConfigNivelIn, ConfigTempIn, ConfigTpaIn
from app.repositories.aquario_repository import AquarioRepository
from app.services.esp32_service import Esp32Service

router = APIRouter(prefix="/api/esp", tags=["Comandos ESP32"], dependencies=[Depends(exigir_autenticacao)])


@router.post("/poll")
async def atualizar_agora(device_id: Optional[str] = Query(default=None)):
    try:
        status_esp = await Esp32Service.consultar_status_ao_vivo(device_id=device_id)
        return {"ok": True, "status": status_esp}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"ESP32 indisponivel na rede local: {exc}")


@router.post("/sync-logs")
async def sincronizar_logs_sd(device_id: Optional[str] = Query(default=None)):
    dev_id = device_id
    if not dev_id:
        disps = AquarioRepository.listar_dispositivos()
        if not disps:
            raise HTTPException(status_code=404, detail="Nenhum dispositivo registrado")
        dev_id = disps[0]["device_id"]

    base = Esp32Service._resolver_base_url(dev_id)
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(f"{base}/api/logs")
            resp.raise_for_status()
            dados = resp.json()

        linhas_tpa = (dados.get("tpa_log") or "").splitlines()
        linhas_err = (dados.get("err_log") or "").splitlines()
        resumo = AquarioRepository.sincronizar_logs_lote(dev_id, linhas_tpa, linhas_err)
        return {"ok": True, **resumo}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao importar logs do SD do ESP32: {exc}")


@router.post("/config/tpa")
async def salvar_config_tpa(cfg: ConfigTpaIn, device_id: Optional[str] = Query(default=None)):
    json_payload = {
        "tpa_periodicidade": cfg.periodicidade,
        "tpa_hora1": cfg.hora1,
        "tpa_hora2": cfg.hora2,
        "aq_dist_max_mm": cfg.aq_max,
        "aq_dist_min_mm": cfg.aq_min,
        "res_dist_max_mm": cfg.res_max,
        "res_dist_min_mm": cfg.res_min,
        "res_volume_total_l": cfg.res_vol,
        "res_percent_critico": cfg.res_crit,
        "tempo_max_drenagem_seg": cfg.t_dreno,
        "tempo_max_enchimento_seg": cfg.t_enche,
        "tempo_pausa_pos_dreno_seg": cfg.t_pausa,
        "tempo_estabilizacao_seg": cfg.t_estab,
        "tolerancia_estabilizacao_mm": cfg.tol_estab,
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_json("api/config_tpa", json_payload, device_id=device_id)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        if device_id:
            AquarioRepository.inserir_evento(device_id, "CONFIG", "", "Parametros de TPA atualizados via painel")
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao TPA no ESP32: {exc}")


@router.post("/config/nivel")
async def salvar_config_nivel(cfg: ConfigNivelIn, device_id: Optional[str] = Query(default=None)):
    json_payload = {
        "nivel_auto_ativo": cfg.ativo,
        "nivel_hora_validacao": cfg.hora,
        "nivel_min_toleravel_mm": cfg.tolerancia_mm,
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_json("api/config_nivel", json_payload, device_id=device_id)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        if device_id:
            AquarioRepository.inserir_evento(
                device_id,
                "NIVEL",
                "",
                f"Ajuste de nivel salvo: ativo={cfg.ativo}, hora={cfg.hora}, tolerancia={cfg.tolerancia_mm}mm",
            )
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao de nivel no ESP32: {exc}")


@router.post("/config/temp")
async def salvar_config_temp(cfg: ConfigTempIn, device_id: Optional[str] = Query(default=None)):
    if cfg.min_liga >= cfg.min_desliga or cfg.max_desliga >= cfg.max_liga:
        raise HTTPException(
            status_code=400,
            detail="Histerese invalida: min_liga deve ser menor que min_desliga, e max_desliga menor que max_liga.",
        )

    json_payload = {
        "temp_controle_ativo": cfg.ativo,
        "temp_min_liga": cfg.min_liga,
        "temp_min_desliga": cfg.min_desliga,
        "temp_max_liga": cfg.max_liga,
        "temp_max_desliga": cfg.max_desliga,
    }
    try:
        status_code, ok, texto = await Esp32Service.enviar_json("api/config_temp", json_payload, device_id=device_id)
        if not ok:
            raise HTTPException(status_code=status_code, detail=texto)
        if device_id:
            AquarioRepository.inserir_evento(
                device_id,
                "CONFIG",
                "",
                f"Ajuste termico salvo: aquec {cfg.min_liga}-{cfg.min_desliga}C | cooler {cfg.max_desliga}-{cfg.max_liga}C",
            )
        return {"ok": True, "resposta": texto}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao salvar configuracao termica no ESP32: {exc}")


@router.post("/comando/{rota:path}")
async def proxy_comando(rota: str, request: Request, device_id: Optional[str] = Query(default=None)):
    body = await request.body()
    content_type = request.headers.get("content-type")
    params = dict(request.query_params)
    params.pop("device_id", None)
    try:
        status_code, ok, texto = await Esp32Service.enviar_comando(
            rota=rota,
            device_id=device_id,
            body=body,
            query_params=params,
            content_type=content_type,
        )
        return JSONResponse(status_code=status_code, content={"ok": ok, "resposta": texto})
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao comunicar com ESP32: {exc}")
