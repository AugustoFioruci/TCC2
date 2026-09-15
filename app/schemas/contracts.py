from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HealthResponse(BaseModel):
    status: str
    database: str
    environment: str


class AcessoCreate(BaseModel):
    codigo_tag: str = Field(min_length=3, max_length=128)
    identificador_leitor: str = Field(min_length=3, max_length=120)
    data_hora: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # Mantido para clientes antigos. O sentido real vem do ponto e do lado do leitor.
    tipo_acesso: Literal["ENTRADA", "SAIDA"] | None = None
    origem: Literal["SIMULADOR", "RFID", "API"] = "API"
    anomalia_esperada: bool | None = None

    @field_validator("data_hora")
    @classmethod
    def ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class AnaliseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_analise: int
    algoritmo: str
    score_anomalia: float
    classificacao: str
    tempo_processamento_ms: float


class AlertaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_alerta: int
    nivel: str
    mensagem: str
    status: str


class AcessoResponse(BaseModel):
    id_acesso: int
    data_hora: datetime
    pessoa: str | None
    codigo_tag_lido: str
    local: str
    area: str
    ponto: str
    tipo_acesso: str
    resultado_leitura: str
    motivo_regra: str
    analises: list[AnaliseResponse]
    alertas: list[AlertaResponse]


class AcessoListItem(BaseModel):
    id_acesso: int
    data_hora: datetime
    pessoa: str | None
    tipos_vinculo: list[str]
    unidades: list[str]
    local: str
    area: str
    ponto: str
    codigo_tag_lido: str
    tipo_acesso: str
    resultado_leitura: str
    motivo_regra: str
    classificacao: str | None
    score_anomalia: float | None
    anomalia_esperada: bool | None


class AlertaListItem(BaseModel):
    id_alerta: int
    data_hora: datetime
    nivel: str
    status: str
    mensagem: str
    id_acesso: int
    pessoa: str | None
    local: str
    area: str
    ponto: str
    algoritmo: str
    score_anomalia: float


class AlertaStatusUpdate(BaseModel):
    status: Literal["NOVO", "EM_ANALISE", "CONFIRMADO", "DESCARTADO"]


class DashboardStats(BaseModel):
    total_acessos: int
    acessos_permitidos: int
    acessos_negados: int
    total_alertas: int
    alertas_novos: int
    anomalias_modelo: int
    latencia_media_ms: float | None
    modelos_ativos: list[str]


class DemoSeedResponse(BaseModel):
    mensagem: str
    codigo_tag_demo: str
    cartoes_demo: dict[str, str]
    leitores: list[str]
    criado: bool
