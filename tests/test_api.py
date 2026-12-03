import base64
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)


def _auth_header() -> dict:
    token = base64.b64encode(f"{settings.panel_user}:{settings.panel_pass}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def test_healthcheck():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_painel_bloqueia_sem_senha():
    res = client.get("/api/dashboard")
    assert res.status_code == 401


@patch("app.controllers.ingest_controller.AquarioRepository.upsert_telemetria")
def test_ingestao_telemetria_multi_esp(mock_upsert):
    payload = {
        "device_id": "ESP32-AQUA01",
        "ip_local": "192.168.15.106",
        "data_hora": "03/12/2026 09:30:00",
        "temperatura": 25.4,
        "aquecedor_ligado": False,
        "cooler_ligado": False,
        "dist_aquario": 149,
        "dist_reservatorio": 320,
        "percent_reservatorio": 72.0,
        "tpa_estado": "OCIOSO",
    }
    res = client.post("/api/ingest/telemetria", json=payload)
    assert res.status_code == 200
    assert res.json() == {"ok": True}
    mock_upsert.assert_called_once()


@patch("app.controllers.painel_controller.AquarioRepository.obter_resumo_dashboard")
def test_dashboard_autenticado_multi_esp(mock_dash):
    mock_dash.return_value = {
        "dispositivos": [{"device_id": "ESP32-AQUA01", "nome": "Aquário Nano", "ip_local": "192.168.15.106"}],
        "device_selecionado": "ESP32-AQUA01",
        "ultima_telemetria": None,
        "historico_tpa": [],
        "eventos_alertas": [],
    }
    res = client.get("/api/dashboard?device_id=ESP32-AQUA01", headers=_auth_header())
    assert res.status_code == 200
    assert res.json()["device_selecionado"] == "ESP32-AQUA01"


@patch("app.controllers.comando_controller.Esp32Service.enviar_json", new_callable=AsyncMock)
@patch("app.controllers.comando_controller.AquarioRepository.inserir_evento")
def test_salvar_config_nivel_remoto(mock_evt, mock_send):
    mock_send.return_value = (200, True, "OK")
    res = client.post(
        "/api/esp/config/nivel?device_id=ESP32-AQUA01",
        headers=_auth_header(),
        json={"ativo": True, "hora": "18:00", "tolerancia_mm": 2},
    )
    assert res.status_code == 200
    assert res.json()["ok"] is True
    mock_send.assert_called_once()
    mock_evt.assert_called_once()


def test_salvar_config_temp_bloqueia_histerese_invertida():
    res = client.post(
        "/api/esp/config/temp",
        headers=_auth_header(),
        json={"ativo": True, "min_liga": 26.0, "min_desliga": 25.0, "max_liga": 27.0, "max_desliga": 26.5},
    )
    assert res.status_code == 400
