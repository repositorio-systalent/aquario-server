CREATE DATABASE IF NOT EXISTS aquario_auto CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE aquario_auto;

CREATE TABLE IF NOT EXISTS dispositivos_esp (
    device_id VARCHAR(64) PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    ip_local VARCHAR(45) NULL,
    ativo TINYINT(1) NOT NULL DEFAULT 1,
    ultimo_contato DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS telemetria (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    data_hora_esp VARCHAR(32) NULL,
    temperatura DECIMAL(5,2) NULL,
    aquecedor_ligado TINYINT(1) NOT NULL DEFAULT 0,
    cooler_ligado TINYINT(1) NOT NULL DEFAULT 0,
    aq_dist_mm INT NULL,
    res_dist_mm INT NULL,
    res_percentual DECIMAL(5,2) NULL,
    res_volume_l DECIMAL(6,2) NULL,
    tpa_estado VARCHAR(40) NULL,
    proxima_tpa VARCHAR(32) NULL,
    ultima_tpa VARCHAR(32) NULL,
    payload_json JSON NULL,
    UNIQUE KEY uk_telemetria_device (device_id),
    CONSTRAINT fk_telemetria_device FOREIGN KEY (device_id) REFERENCES dispositivos_esp(device_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS historico_tpa (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    data_hora_esp VARCHAR(32) NULL,
    detalhe VARCHAR(255) NOT NULL,
    INDEX idx_tpa_device_criado (device_id, criado_em),
    CONSTRAINT fk_tpa_device FOREIGN KEY (device_id) REFERENCES dispositivos_esp(device_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS eventos_alertas (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    tipo VARCHAR(32) NOT NULL,
    data_hora_esp VARCHAR(32) NULL,
    detalhe VARCHAR(255) NOT NULL,
    INDEX idx_eventos_device_criado (device_id, criado_em),
    CONSTRAINT fk_eventos_device FOREIGN KEY (device_id) REFERENCES dispositivos_esp(device_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS backup_configuracoes_esp (
    device_id VARCHAR(64) PRIMARY KEY,
    config_json JSON NOT NULL,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_backup_device FOREIGN KEY (device_id) REFERENCES dispositivos_esp(device_id) ON DELETE CASCADE
);
