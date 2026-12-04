import json
from typing import Any, Dict, List, Optional
from app.core.database import get_connection


class AquarioRepository:
    @staticmethod
    def registrar_ou_atualizar_dispositivo(
        device_id: str,
        nome: Optional[str] = None,
        ip_local: Optional[str] = None,
    ) -> None:
        conn = get_connection()
        try:
            cur = conn.cursor()
            nome_padrao = nome.strip() if nome and nome.strip() else device_id
            sql = """
                INSERT INTO dispositivos_esp (device_id, nome, ip_local)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    ip_local = COALESCE(%s, ip_local),
                    ultimo_contato = CURRENT_TIMESTAMP
            """
            cur.execute(sql, (device_id, nome_padrao, ip_local, ip_local))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def listar_dispositivos() -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT device_id, nome, ip_local, ativo, ultimo_contato FROM dispositivos_esp ORDER BY criado_em ASC"
            )
            return cur.fetchall()
        finally:
            conn.close()

    @staticmethod
    def obter_dispositivo(device_id: str) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM dispositivos_esp WHERE device_id = %s", (device_id,))
            return cur.fetchone()
        finally:
            conn.close()

    @staticmethod
    def atualizar_dispositivo(device_id: str, nome: str, ip_local: Optional[str]) -> None:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE dispositivos_esp SET nome = %s, ip_local = COALESCE(%s, ip_local) WHERE device_id = %s",
                (nome.strip(), ip_local.strip() if ip_local else None, device_id),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def excluir_dispositivo(device_id: str) -> bool:
        conn = get_connection()
        try:
            cur = conn.cursor()
            # Exclui explicitamente registros dependentes e o dispositivo (garante limpeza mesmo sem CASCADE no schema legado)
            cur.execute("DELETE FROM backup_configuracoes_esp WHERE device_id = %s", (device_id,))
            cur.execute("DELETE FROM telemetria WHERE device_id = %s", (device_id,))
            cur.execute("DELETE FROM historico_tpa WHERE device_id = %s", (device_id,))
            cur.execute("DELETE FROM eventos_alertas WHERE device_id = %s", (device_id,))
            cur.execute("DELETE FROM dispositivos_esp WHERE device_id = %s", (device_id,))
            apagados = cur.rowcount
            conn.commit()
            return apagados > 0
        finally:
            conn.close()

    @staticmethod
    def upsert_backup_configuracao(device_id: str, config_json: Dict[str, Any], ip_origem: Optional[str] = None) -> None:
        dev_id = device_id.strip()
        AquarioRepository.registrar_ou_atualizar_dispositivo(
            device_id=dev_id,
            nome=config_json.get("device_nome"),
            ip_local=ip_origem,
        )
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS backup_configuracoes_esp (
                    device_id VARCHAR(64) PRIMARY KEY,
                    config_json JSON NOT NULL,
                    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    CONSTRAINT fk_backup_device FOREIGN KEY (device_id) REFERENCES dispositivos_esp(device_id) ON DELETE CASCADE
                )
                """
            )
            payload_str = json.dumps(config_json, ensure_ascii=False)
            cur.execute(
                """
                INSERT INTO backup_configuracoes_esp (device_id, config_json)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE
                    config_json = VALUES(config_json),
                    atualizado_em = CURRENT_TIMESTAMP
                """,
                (dev_id, payload_str),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def obter_backup_configuracao(device_id: str) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT device_id, config_json, atualizado_em FROM backup_configuracoes_esp WHERE device_id = %s",
                (device_id.strip(),),
            )
            row = cur.fetchone()
            if not row:
                return None
            cfg = row["config_json"]
            if isinstance(cfg, str):
                cfg = json.loads(cfg)
            return {
                "device_id": row["device_id"],
                "config_json": cfg,
                "atualizado_em": row["atualizado_em"],
            }
        except Exception:
            return None
        finally:
            conn.close()

    @staticmethod
    def upsert_telemetria(payload: Dict[str, Any], ip_origem: Optional[str] = None) -> None:
        device_id = (payload.get("device_id") or "ESP32-PADRAO").strip()
        ip_esp = payload.get("ip_local") or ip_origem
        AquarioRepository.registrar_ou_atualizar_dispositivo(
            device_id=device_id,
            nome=payload.get("device_nome"),
            ip_local=ip_esp,
        )

        conn = get_connection()
        try:
            cur = conn.cursor()
            aq_dist = payload.get("dist_aquario") if payload.get("dist_aquario") is not None else payload.get("aq_dist_mm")
            res_dist = payload.get("dist_reservatorio") if payload.get("dist_reservatorio") is not None else payload.get("res_dist_mm")
            res_perc = payload.get("percent_reservatorio") if payload.get("percent_reservatorio") is not None else payload.get("res_percentual")
            res_vol = payload.get("volume_reservatorio") if payload.get("volume_reservatorio") is not None else payload.get("res_volume_l")
            aquecedor = payload.get("aquecedor_ligado") if payload.get("aquecedor_ligado") is not None else payload.get("aquecedor")
            cooler = payload.get("cooler_ligado") if payload.get("cooler_ligado") is not None else payload.get("cooler")
            payload_str = json.dumps(payload, ensure_ascii=False)

            sql = """
                INSERT INTO telemetria (
                    device_id, data_hora_esp, temperatura, aquecedor_ligado, cooler_ligado,
                    aq_dist_mm, res_dist_mm, res_percentual, res_volume_l,
                    tpa_estado, proxima_tpa, ultima_tpa, payload_json
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    data_hora_esp = VALUES(data_hora_esp),
                    temperatura = VALUES(temperatura),
                    aquecedor_ligado = VALUES(aquecedor_ligado),
                    cooler_ligado = VALUES(cooler_ligado),
                    aq_dist_mm = VALUES(aq_dist_mm),
                    res_dist_mm = VALUES(res_dist_mm),
                    res_percentual = VALUES(res_percentual),
                    res_volume_l = VALUES(res_volume_l),
                    tpa_estado = VALUES(tpa_estado),
                    proxima_tpa = VALUES(proxima_tpa),
                    ultima_tpa = VALUES(ultima_tpa),
                    payload_json = VALUES(payload_json),
                    atualizado_em = CURRENT_TIMESTAMP
            """
            cur.execute(
                sql,
                (
                    device_id,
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
                    payload_str,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def inserir_evento(device_id: str, tipo: str, data_hora: str, detalhe: str) -> None:
        dev_id = (device_id or "ESP32-PADRAO").strip()
        AquarioRepository.registrar_ou_atualizar_dispositivo(device_id=dev_id)

        conn = get_connection()
        try:
            cur = conn.cursor()
            tipo_up = tipo.upper()
            if tipo_up in ("TPA", "EXECUCAO"):
                cur.execute(
                    "INSERT INTO historico_tpa (device_id, data_hora_esp, detalhe) VALUES (%s, %s, %s)",
                    (dev_id, data_hora, detalhe),
                )
            else:
                cur.execute(
                    "INSERT INTO eventos_alertas (device_id, tipo, data_hora_esp, detalhe) VALUES (%s, %s, %s, %s)",
                    (dev_id, tipo_up, data_hora, detalhe),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def sincronizar_logs_lote(device_id: str, linhas_tpa: List[str], linhas_erros: List[str]) -> Dict[str, int]:
        dev_id = (device_id or "ESP32-PADRAO").strip()
        AquarioRepository.registrar_ou_atualizar_dispositivo(device_id=dev_id)
        inseridos_tpa = 0
        inseridos_err = 0

        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT detalhe FROM historico_tpa WHERE device_id = %s", (dev_id,))
            existentes_tpa = {row[0] for row in cur.fetchall()}

            for linha in linhas_tpa:
                txt = linha.strip()
                if not txt or "Nenhum registro" in txt or "Arquivo vazio" in txt or txt in existentes_tpa:
                    continue
                data_esp = txt[:19] if len(txt) >= 19 else ""
                cur.execute(
                    "INSERT INTO historico_tpa (device_id, data_hora_esp, detalhe) VALUES (%s, %s, %s)",
                    (dev_id, data_esp, txt[:255]),
                )
                existentes_tpa.add(txt)
                inseridos_tpa += 1

            cur.execute("SELECT data_hora_esp, detalhe FROM eventos_alertas WHERE device_id = %s", (dev_id,))
            rows_err = cur.fetchall()
            existentes_err = {f"[{r[0]}] {r[1]}" if r[0] else r[1] for r in rows_err}
            detalhes_err_puros = {r[1] for r in rows_err}

            for linha in linhas_erros:
                txt = linha.strip()
                if not txt or "Nenhum registro" in txt or "Arquivo vazio" in txt:
                    continue
                if txt in existentes_err or txt in detalhes_err_puros:
                    continue
                data_esp = ""
                detalhe = txt
                if txt.startswith("[") and "]" in txt:
                    idx = txt.find("]")
                    data_esp = txt[1:idx].strip()[:32]
                    detalhe = txt[idx + 1 :].strip()
                if detalhe in detalhes_err_puros:
                    continue
                cur.execute(
                    "INSERT INTO eventos_alertas (device_id, tipo, data_hora_esp, detalhe) VALUES (%s, %s, %s, %s)",
                    (dev_id, "ALERTA", data_esp, detalhe[:255]),
                )
                existentes_err.add(txt)
                detalhes_err_puros.add(detalhe)
                inseridos_err += 1

            conn.commit()
            return {"tpas_importadas": inseridos_tpa, "alertas_importados": inseridos_err}
        finally:
            conn.close()

    @staticmethod
    def obter_resumo_dashboard(
        device_id: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> Dict[str, Any]:
        dispositivos = AquarioRepository.listar_dispositivos()
        if not dispositivos:
            return {
                "dispositivos": [],
                "device_selecionado": None,
                "ultima_telemetria": None,
                "historico_tpa": [],
                "eventos_alertas": [],
                "backup_config": None,
            }

        ids_validos = {d["device_id"] for d in dispositivos}
        selecionado = device_id if device_id in ids_validos else dispositivos[0]["device_id"]

        conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM telemetria WHERE device_id = %s LIMIT 1", (selecionado,))
            ultima = cur.fetchone()

            filtro_sql = ""
            params_tpa: List[Any] = [selecionado]
            params_err: List[Any] = [selecionado]

            if data_inicio:
                filtro_sql += " AND DATE(COALESCE(STR_TO_DATE(SUBSTRING(data_hora_esp, 1, 10), '%d/%m/%Y'), criado_em)) >= %s"
                params_tpa.append(data_inicio)
                params_err.append(data_inicio)
            if data_fim:
                filtro_sql += " AND DATE(COALESCE(STR_TO_DATE(SUBSTRING(data_hora_esp, 1, 10), '%d/%m/%Y'), criado_em)) <= %s"
                params_tpa.append(data_fim)
                params_err.append(data_fim)

            cur.execute(
                f"SELECT id, criado_em, data_hora_esp, detalhe FROM historico_tpa WHERE device_id = %s{filtro_sql} ORDER BY id DESC LIMIT 100",
                tuple(params_tpa),
            )
            tpas = cur.fetchall()

            cur.execute(
                f"SELECT id, criado_em, tipo, data_hora_esp, detalhe FROM eventos_alertas WHERE device_id = %s{filtro_sql} ORDER BY id DESC LIMIT 100",
                tuple(params_err),
            )
            alertas = cur.fetchall()

            backup_info = AquarioRepository.obter_backup_configuracao(selecionado)

            return {
                "dispositivos": dispositivos,
                "device_selecionado": selecionado,
                "ultima_telemetria": ultima,
                "historico_tpa": tpas,
                "eventos_alertas": alertas,
                "backup_config": backup_info,
            }
        finally:
            conn.close()
