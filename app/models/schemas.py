from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class TelemetriaIn(BaseModel):
    model_config = ConfigDict(extra="allow")

    device_id: str = "ESP32-PADRAO"
    device_nome: Optional[str] = None
    ip_local: Optional[str] = None
    data_hora: Optional[str] = None
    temperatura: Optional[float] = None
    aquecedor_ligado: Optional[bool] = False
    cooler_ligado: Optional[bool] = False
    dist_aquario: Optional[int] = None
    dist_reservatorio: Optional[int] = None
    percent_reservatorio: Optional[float] = None
    volume_reservatorio: Optional[float] = None
    tpa_estado: Optional[str] = None
    proxima_tpa: Optional[str] = None
    ultima_tpa: Optional[str] = None


class EventoIn(BaseModel):
    device_id: str = "ESP32-PADRAO"
    tipo: str = "ALERTA"
    data_hora: str = ""
    detalhe: str = ""


class BackupConfigIn(BaseModel):
    device_id: str = Field(min_length=2, max_length=64)
    config_json: Dict[str, Any]


class DispositivoUpdateIn(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    ip_local: Optional[str] = Field(default=None, max_length=45)


class ConfigTpaIn(BaseModel):
    periodicidade: int = Field(ge=1, le=2)
    hora1: str = Field(pattern=r"^\d{2}:\d{2}$")
    hora2: str = Field(default="21:00", pattern=r"^\d{2}:\d{2}$")
    aq_max: int = Field(ge=20, le=1000)
    aq_min: int = Field(ge=20, le=1000)
    res_max: int = Field(ge=20, le=1500)
    res_min: int = Field(ge=20, le=1500)
    res_vol: float = Field(gt=0, le=500)
    res_crit: float = Field(ge=1, le=90)
    t_dreno: int = Field(ge=5, le=600)
    t_enche: int = Field(ge=5, le=900)
    t_pausa: int = Field(ge=0, le=600)
    t_estab: int = Field(ge=0, le=300)
    tol_estab: int = Field(ge=0, le=50)


class ConfigNivelIn(BaseModel):
    ativo: bool = True
    hora: str = Field(pattern=r"^\d{2}:\d{2}$")
    tolerancia_mm: int = Field(ge=1, le=100)


class ConfigTempIn(BaseModel):
    ativo: bool = True
    min_liga: float = Field(ge=15.0, le=35.0)
    min_desliga: float = Field(ge=15.0, le=35.0)
    max_liga: float = Field(ge=15.0, le=35.0)
    max_desliga: float = Field(ge=15.0, le=35.0)
