CREATE DATABASE IF NOT EXISTS aquario_auto
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE aquario_auto;

CREATE TABLE IF NOT EXISTS telemetria (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  data_hora_esp VARCHAR(32) NULL,
  temperatura DECIMAL(5,2) NULL,
  aquecedor_ligado TINYINT(1) DEFAULT 0,
  cooler_ligado TINYINT(1) DEFAULT 0,
  aq_dist_mm INT NULL,
  res_dist_mm INT NULL,
  res_percentual DECIMAL(5,2) NULL,
  res_volume_l DECIMAL(6,2) NULL,
  tpa_estado VARCHAR(40) NULL,
  proxima_tpa VARCHAR(32) NULL,
  ultima_tpa VARCHAR(32) NULL,
  payload_json JSON NULL,
  INDEX idx_criado_em (criado_em)
);

CREATE TABLE IF NOT EXISTS historico_tpa (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  data_hora_esp VARCHAR(32) NULL,
  detalhe VARCHAR(255) NOT NULL,
  INDEX idx_tpa_criado (criado_em)
);

CREATE TABLE IF NOT EXISTS eventos_alertas (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  tipo VARCHAR(32) NOT NULL,
  data_hora_esp VARCHAR(32) NULL,
  detalhe VARCHAR(255) NOT NULL,
  INDEX idx_evento_criado (criado_em)
);