from typing import Any, Dict, Tuple
import httpx
from app.core.config import settings
from app.repositories.aquario_repository import AquarioRepository


class Esp32Service:
    @staticmethod
    async def consultar_status_ao_vivo() -> Dict[str, Any]:
        base = settings.esp32_base_url.rstrip("/")
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp_status = await client.get(f"{base}/api/status")
            resp_status.raise_for_status()
            data = resp_status.json()

            try:
                resp_cfg = await client.get(f"{base}/api/config")
                if resp_cfg.is_success:
                    data.update(resp_cfg.json())
            except Exception:
                pass

            AquarioRepository.inserir_telemetria(data)
            return data

    @staticmethod
    async def enviar_comando(
        rota: str,
        body: bytes = b"",
        query_params: Dict[str, str] | None = None,
        content_type: str | None = None,
    ) -> Tuple[int, bool, str]:
        url = f"{settings.esp32_base_url.rstrip('/')}/{rota.lstrip('/')}"
        headers = {"Content-Type": content_type} if content_type else {}
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, content=body, params=query_params or {}, headers=headers)
            return resp.status_code, resp.is_success, resp.text

    @staticmethod
    async def enviar_formulario(rota: str, form_data: Dict[str, Any]) -> Tuple[int, bool, str]:
        url = f"{settings.esp32_base_url.rstrip('/')}/{rota.lstrip('/')}"
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, data=form_data)
            return resp.status_code, resp.is_success, resp.text