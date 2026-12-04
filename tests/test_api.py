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
        "data_hora": "04/12/2026 19:00:00",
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


@patch("app.controllers.ingest_controller.AquarioRepository.upsert_backup_configuracao")
def test_ingestao_e_consulta_backup_config(mock_upsert_bkp):
    res = client.post(
        "/api/ingest/backup",
        json={"device_id": "ESP32-AQUA01", "config_json": {"wifi_ssid": "BARROS1", "aq_dist_max_mm": 150}},
    )
    assert res.status_code == 200
    assert res.json() == {"ok": True}
    mock_upsert_bkp.assert_called_once()


@patch("app.controllers.ingest_controller.AquarioRepository.obter_backup_configuracao")
def test_recuperar_backup_config_esp(mock_get_bkp):
    mock_get_bkp.return_value = {
        "device_id": "ESP32-AQUA01",
        "config_json": {"wifi_ssid": "BARROS1", "aq_dist_max_mm": 150},
        "atualizado_em": "2026-12-04 00:00:05",
    }
    res = client.get("/api/ingest/backup/ESP32-AQUA01")
    assert res.status_code == 200
    assert res.json()["config_json"]["aq_dist_max_mm"] == 150


@patch("app.controllers.painel_controller.AquarioRepository.excluir_dispositivo")
def test_excluir_dispositivo_iot(mock_del):
    mock_del.return_value = True
    res = client.delete("/api/dispositivos/ESP32-AQUA01", headers=_auth_header())
    assert res.status_code == 200
    assert res.json() == {"ok": True}
    mock_del.assert_called_once_with("ESP32-AQUA01")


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
