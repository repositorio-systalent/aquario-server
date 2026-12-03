from typing import Any, Dict, Optional, Tuple
import httpx
from app.core.config import settings
from app.repositories.aquario_repository import AquarioRepository


class Esp32Service:
    @staticmethod
    def _resolver_base_url(device_id: Optional[str] = None) -> str:
        if device_id:
            disp = AquarioRepository.obter_dispositivo(device_id)
            if disp and disp.get("ip_local"):
                ip = disp["ip_local"].strip()
                return ip if ip.startswith("http") else f"http://{ip}"
        return settings.esp32_base_url.rstrip("/")

    @staticmethod
    async def consultar_status_ao_vivo(device_id: Optional[str] = None) -> Dict[str, Any]:
        base = Esp32Service._resolver_base_url(device_id)
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp_status = await client.get(f"{base}/api/status")
            resp_status.raise_for_status()
            data = resp_status.json()
            if device_id and not data.get("device_id"):
                data["device_id"] = device_id

            try:
                resp_cfg = await client.get(f"{base}/api/config")
                if resp_cfg.is_success:
                    data.update(resp_cfg.json())
            except Exception:
                pass

            AquarioRepository.upsert_telemetria(data)
            return data

    @staticmethod
    async def enviar_comando(
        rota: str,
        device_id: Optional[str] = None,
        body: bytes = b"",
        query_params: Dict[str, str] | None = None,
        content_type: str | None = None,
    ) -> Tuple[int, bool, str]:
        base = Esp32Service._resolver_base_url(device_id)
        url = f"{base}/{rota.lstrip('/')}"
        headers = {"Content-Type": content_type} if content_type else {}
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, content=body, params=query_params or {}, headers=headers)
            return resp.status_code, resp.is_success, resp.text

    @staticmethod
    async def enviar_json(
        rota: str,
        json_data: Dict[str, Any],
        device_id: Optional[str] = None,
    ) -> Tuple[int, bool, str]:
        base = Esp32Service._resolver_base_url(device_id)
        url = f"{base}/{rota.lstrip('/')}"
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=json_data)
            return resp.status_code, resp.is_success, resp.text
