import json
from typing import Any, Dict
from app.core.database import get_connection


class AquarioRepository:
    @staticmethod
    def inserir_telemetria(payload: Dict[str, Any]) -> None:
        conn = get_connection()
        try:
            cur = conn.cursor()
            sql = """
                INSERT INTO telemetria (
                    data_hora_esp, temperatura, aquecedor_ligado, cooler_ligado,
                    aq_dist_mm, res_dist_mm, res_percentual, res_volume_l,
                    tpa_estado, proxima_tpa, ultima_tpa, payload_json
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            aq_dist = payload.get("dist_aquario") if payload.get("dist_aquario") is not None else payload.get("aq_dist_mm")
            res_dist = payload.get("dist_reservatorio") if payload.get("dist_reservatorio") is not None else payload.get("res_dist_mm")
            res_perc = payload.get("percent_reservatorio") if payload.get("percent_reservatorio") is not None else payload.get("res_percentual")
            res_vol = payload.get("volume_reservatorio") if payload.get("volume_reservatorio") is not None else payload.get("res_volume_l")
            aquecedor = payload.get("aquecedor_ligado") if payload.get("aquecedor_ligado") is not None else payload.get("aquecedor")
            cooler = payload.get("cooler_ligado") if payload.get("cooler_ligado") is not None else payload.get("cooler")

            cur.execute(
                sql,
                (
                    payload.get("data_hora"),
                    payload.get("temperatura"),
                    1 if aquecedor else 0,
                    1 if cooler else 0,
                    aq_dist,
                    res_dist,
                    res_perc,
                    res_vol,
                    payload.get("tpa_estado"),
                    payload.get("proxima_tpa"),
                    payload.get("ultima_tpa"),
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def inserir_evento(tipo: str, data_hora: str, detalhe: str) -> None:
        conn = get_connection()
        try:
            cur = conn.cursor()
            if tipo.upper() == "TPA":
                cur.execute(
                    "INSERT INTO historico_tpa (data_hora_esp, detalhe) VALUES (%s, %s)",
                    (data_hora, detalhe),
                )
            else:
                cur.execute(
                    "INSERT INTO eventos_alertas (tipo, data_hora_esp, detalhe) VALUES (%s, %s, %s)",
                    (tipo.upper(), data_hora, detalhe),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def obter_resumo_dashboard() -> Dict[str, Any]:
        conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM telemetria ORDER BY id DESC LIMIT 1")
            ultima = cur.fetchone()

            cur.execute(
                "SELECT id, criado_em, data_hora_esp, detalhe FROM historico_tpa ORDER BY id DESC LIMIT 30"
            )
            tpas = cur.fetchall()

            cur.execute(
                "SELECT id, criado_em, tipo, data_hora_esp, detalhe FROM eventos_alertas ORDER BY id DESC LIMIT 50"
            )
            alertas = cur.fetchall()

            return {
                "ultima_telemetria": ultima,
                "historico_tpa": tpas,
                "eventos_alertas": alertas,
            }
        finally:
            conn.close()