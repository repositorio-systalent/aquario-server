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


@patch("app.controllers.ingest_controller.AquarioRepository.inserir_telemetria")
def test_ingestao_telemetria_lan(mock_insert):
    payload = {
        "data_hora": "29/11/2026 18:15:00",
        "temperatura": 25.4,
        "aquecedor": False,
        "cooler": False,
        "aq_dist_mm": 146,
        "res_dist_mm": 320,
        "res_percentual": 72.0,
        "tpa_estado": "OCIOSO",
    }
    res = client.post("/api/ingest/telemetria", json=payload)
    assert res.status_code == 200
    assert res.json() == {"ok": True}
    mock_insert.assert_called_once()


@patch("app.controllers.painel_controller.AquarioRepository.obter_resumo_dashboard")
def test_dashboard_autenticado(mock_dash):
    mock_dash.return_value = {"ultima_telemetria": None, "historico_tpa": [], "eventos_alertas": []}
    res = client.get("/api/dashboard", headers=_auth_header())
    assert res.status_code == 200
    assert "ultima_telemetria" in res.json()


@patch("app.controllers.comando_controller.Esp32Service.enviar_formulario", new_callable=AsyncMock)
def test_salvar_config_nivel_remoto(mock_send):
    mock_send.return_value = (200, True, "OK")
    res = client.post(
        "/api/esp/config/nivel",
        headers=_auth_header(),
        json={"ativo": True, "hora": "15:00", "tolerancia_mm": 3},
    )
    assert res.status_code == 200
    assert res.json()["ok"] is True
    mock_send.assert_called_once()


def test_salvar_config_temp_bloqueia_histerese_invertida():
    res = client.post(
        "/api/esp/config/temp",
        headers=_auth_header(),
        json={"ativo": True, "min_liga": 26.0, "min_desliga": 25.0, "max_liga": 27.0, "max_desliga": 26.5},
    )
    assert res.status_code == 400