from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy import (
    text as sql_text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Pessoa(Base):
    __tablename__ = "pessoa"

    id_pessoa: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    documento: Mapped[str | None] = mapped_column(String(80), unique=True)
    email: Mapped[str | None] = mapped_column(String(180))

    vinculos: Mapped[list[Vinculo]] = relationship(back_populates="pessoa")
    cartoes: Mapped[list[CartaoRFID]] = relationship(back_populates="pessoa")


class UnidadeOrganizacional(Base):
    __tablename__ = "unidade_organizacional"

    id_unidade: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    tipo_unidade: Mapped[str] = mapped_column(String(80), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    vinculos: Mapped[list[Vinculo]] = relationship(back_populates="unidade")
    areas: Mapped[list[AreaAcesso]] = relationship(back_populates="unidade")


class Local(Base):
    __tablename__ = "local"

    id_local: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    tipo_local: Mapped[str] = mapped_column(String(80), nullable=False)
    endereco: Mapped[str | None] = mapped_column(String(240))
    cidade: Mapped[str | None] = mapped_column(String(120))
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    areas: Mapped[list[AreaAcesso]] = relationship(back_populates="local")


class PerfilAcesso(Base):
    __tablename__ = "perfil_acesso"

    id_perfil: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    vinculos: Mapped[list[Vinculo]] = relationship(back_populates="perfil")
    permissoes: Mapped[list[PermissaoAcesso]] = relationship(back_populates="perfil")


class Vinculo(Base):
    __tablename__ = "vinculo"

    id_vinculo: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_pessoa: Mapped[int] = mapped_column(
        ForeignKey("pessoa.id_pessoa", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_unidade: Mapped[int | None] = mapped_column(
        ForeignKey("unidade_organizacional.id_unidade", ondelete="RESTRICT"), index=True
    )
    id_perfil: Mapped[int] = mapped_column(
        ForeignKey("perfil_acesso.id_perfil", ondelete="RESTRICT"), nullable=False, index=True
    )
    tipo_vinculo: Mapped[str] = mapped_column(String(24), nullable=False)
    papel_funcao: Mapped[str] = mapped_column(String(140), nullable=False)
    organizacao_origem: Mapped[str | None] = mapped_column(String(180))
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    data_fim: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ATIVO", index=True)

    pessoa: Mapped[Pessoa] = relationship(back_populates="vinculos")
    unidade: Mapped[UnidadeOrganizacional | None] = relationship(back_populates="vinculos")
    perfil: Mapped[PerfilAcesso] = relationship(back_populates="vinculos")

    __table_args__ = (
        CheckConstraint(
            "tipo_vinculo IN ('FUNCIONARIO','TERCEIRIZADO','ESTUDANTE','VISITANTE')",
            name="vinculo_tipo_check",
        ),
        CheckConstraint(
            "status IN ('ATIVO','SUSPENSO','ENCERRADO')",
            name="vinculo_status_check",
        ),
        CheckConstraint(
            "data_fim IS NULL OR data_fim >= data_inicio",
            name="vinculo_periodo_check",
        ),
    )


class CartaoRFID(Base):
    __tablename__ = "cartao_rfid"

    id_cartao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_pessoa: Mapped[int] = mapped_column(
        ForeignKey("pessoa.id_pessoa", ondelete="RESTRICT"), nullable=False, index=True
    )
    codigo_tag: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ATIVO")
    data_emissao: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    data_bloqueio: Mapped[date | None] = mapped_column(Date)

    pessoa: Mapped[Pessoa] = relationship(back_populates="cartoes")
    registros: Mapped[list[RegistroAcesso]] = relationship(back_populates="cartao")

    __table_args__ = (
        CheckConstraint(
            "status IN ('ATIVO','BLOQUEADO','INATIVO')",
            name="cartao_rfid_status_check",
        ),
        Index(
            "uq_cartao_rfid_pessoa_ativo",
            "id_pessoa",
            unique=True,
            postgresql_where=sql_text("status = 'ATIVO'"),
            sqlite_where=sql_text("status = 'ATIVO'"),
        ),
    )


class AreaAcesso(Base):
    __tablename__ = "area_acesso"

    id_area: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_local: Mapped[int] = mapped_column(
        ForeignKey("local.id_local", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_unidade: Mapped[int | None] = mapped_column(
        ForeignKey("unidade_organizacional.id_unidade", ondelete="RESTRICT"), index=True
    )
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    tipo_area: Mapped[str] = mapped_column(String(80), nullable=False)
    nivel_restricao: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    hora_inicio: Mapped[time] = mapped_column(Time, nullable=False, default=time(0, 0))
    hora_fim: Mapped[time] = mapped_column(Time, nullable=False, default=time(23, 59, 59))
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    local: Mapped[Local] = relationship(back_populates="areas")
    unidade: Mapped[UnidadeOrganizacional | None] = relationship(back_populates="areas")
    permissoes: Mapped[list[PermissaoAcesso]] = relationship(back_populates="area")
    pontos_origem: Mapped[list[PontoAcesso]] = relationship(
        back_populates="area_origem", foreign_keys="PontoAcesso.id_area_origem"
    )
    pontos_destino: Mapped[list[PontoAcesso]] = relationship(
        back_populates="area_destino", foreign_keys="PontoAcesso.id_area_destino"
    )

    __table_args__ = (
        UniqueConstraint("id_local", "nome", name="uq_area_acesso_local_nome"),
        CheckConstraint(
            "nivel_restricao BETWEEN 1 AND 5",
            name="area_acesso_nivel_restricao_check",
        ),
    )


class PermissaoAcesso(Base):
    __tablename__ = "permissao_acesso"

    id_permissao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_perfil: Mapped[int] = mapped_column(
        ForeignKey("perfil_acesso.id_perfil", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_area: Mapped[int] = mapped_column(
        ForeignKey("area_acesso.id_area", ondelete="RESTRICT"), nullable=False, index=True
    )
    hora_inicio: Mapped[time] = mapped_column(Time, nullable=False, default=time(8, 0))
    hora_fim: Mapped[time] = mapped_column(Time, nullable=False, default=time(18, 0))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ATIVA")

    perfil: Mapped[PerfilAcesso] = relationship(back_populates="permissoes")
    area: Mapped[AreaAcesso] = relationship(back_populates="permissoes")
    dias: Mapped[list[PermissaoDia]] = relationship(
        back_populates="permissao", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('ATIVA','SUSPENSA','ENCERRADA')",
            name="permissao_acesso_status_check",
        ),
    )


class PermissaoDia(Base):
    __tablename__ = "permissao_dia"

    id_permissao: Mapped[int] = mapped_column(
        ForeignKey("permissao_acesso.id_permissao", ondelete="CASCADE"), primary_key=True
    )
    dia_semana: Mapped[str] = mapped_column(String(12), primary_key=True)

    permissao: Mapped[PermissaoAcesso] = relationship(back_populates="dias")

    __table_args__ = (
        CheckConstraint(
            "dia_semana IN ('SEGUNDA','TERCA','QUARTA','QUINTA','SEXTA','SABADO','DOMINGO')",
            name="permissao_dia_semana_check",
        ),
    )


class PontoAcesso(Base):
    __tablename__ = "ponto_acesso"

    id_ponto: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_area_origem: Mapped[int | None] = mapped_column(
        ForeignKey("area_acesso.id_area", ondelete="RESTRICT"), index=True
    )
    id_area_destino: Mapped[int | None] = mapped_column(
        ForeignKey("area_acesso.id_area", ondelete="RESTRICT"), index=True
    )
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    tipo: Mapped[str] = mapped_column(String(60), nullable=False)
    sentido_controlado: Mapped[str] = mapped_column(
        String(20), nullable=False, default="BIDIRECIONAL"
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ATIVO")

    area_origem: Mapped[AreaAcesso | None] = relationship(
        back_populates="pontos_origem", foreign_keys=[id_area_origem]
    )
    area_destino: Mapped[AreaAcesso | None] = relationship(
        back_populates="pontos_destino", foreign_keys=[id_area_destino]
    )
    leitores: Mapped[list[LeitorRFID]] = relationship(back_populates="ponto")

    __table_args__ = (
        CheckConstraint(
            "id_area_origem IS NOT NULL OR id_area_destino IS NOT NULL",
            name="ponto_acesso_possui_area_check",
        ),
        CheckConstraint(
            "id_area_origem IS NULL OR id_area_destino IS NULL OR "
            "id_area_origem <> id_area_destino",
            name="ponto_acesso_areas_distintas_check",
        ),
        CheckConstraint(
            "sentido_controlado IN ('UNIDIRECIONAL','BIDIRECIONAL')",
            name="ponto_acesso_sentido_check",
        ),
        CheckConstraint(
            "status IN ('ATIVO','INATIVO','MANUTENCAO')",
            name="ponto_acesso_status_check",
        ),
    )


class LeitorRFID(Base):
    __tablename__ = "leitor_rfid"

    id_leitor: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_ponto: Mapped[int] = mapped_column(
        ForeignKey("ponto_acesso.id_ponto", ondelete="RESTRICT"), nullable=False, index=True
    )
    identificador: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    lado: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ATIVO")
    ultimo_ping: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    ponto: Mapped[PontoAcesso] = relationship(back_populates="leitores")
    registros: Mapped[list[RegistroAcesso]] = relationship(back_populates="leitor")

    __table_args__ = (
        CheckConstraint(
            "lado IN ('ORIGEM','DESTINO')",
            name="leitor_rfid_lado_check",
        ),
        CheckConstraint(
            "status IN ('ATIVO','INATIVO','MANUTENCAO')",
            name="leitor_rfid_status_check",
        ),
    )


class RegistroAcesso(Base):
    __tablename__ = "registro_acesso"

    id_acesso: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cartao: Mapped[int | None] = mapped_column(
        ForeignKey("cartao_rfid.id_cartao", ondelete="RESTRICT"), index=True
    )
    id_leitor: Mapped[int] = mapped_column(
        ForeignKey("leitor_rfid.id_leitor", ondelete="RESTRICT"), nullable=False, index=True
    )
    codigo_tag_lido: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    tipo_acesso: Mapped[str] = mapped_column(String(20), nullable=False)
    resultado_leitura: Mapped[str] = mapped_column(String(12), nullable=False)
    motivo_regra: Mapped[str] = mapped_column(String(240), nullable=False)
    origem: Mapped[str] = mapped_column(String(20), nullable=False, default="SIMULADOR")
    anomalia_esperada: Mapped[bool | None] = mapped_column(Boolean)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    cartao: Mapped[CartaoRFID | None] = relationship(back_populates="registros")
    leitor: Mapped[LeitorRFID] = relationship(back_populates="registros")
    analises: Mapped[list[AnaliseModelo]] = relationship(back_populates="acesso")

    __table_args__ = (
        CheckConstraint(
            "tipo_acesso IN ('ENTRADA','SAIDA','ORIGEM_DESTINO','DESTINO_ORIGEM')",
            name="registro_acesso_tipo_acesso_check",
        ),
        CheckConstraint(
            "resultado_leitura IN ('PERMITIDO','NEGADO')",
            name="registro_acesso_resultado_leitura_check",
        ),
        CheckConstraint(
            "origem IN ('SIMULADOR','RFID','API')",
            name="registro_acesso_origem_check",
        ),
        Index("ix_registro_cartao_data", "id_cartao", "data_hora"),
        Index("ix_registro_tag_data", "codigo_tag_lido", "data_hora"),
    )


class ModeloDeteccao(Base):
    __tablename__ = "modelo_deteccao"

    id_modelo: Mapped[int] = mapped_column(Integer, primary_key=True)
    algoritmo: Mapped[str] = mapped_column(String(80), nullable=False)
    versao: Mapped[str] = mapped_column(String(40), nullable=False)
    hiperparametros: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    metricas: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    limiar_anomalia: Mapped[float] = mapped_column(Float, nullable=False)
    data_treinamento: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    artifact_path: Mapped[str] = mapped_column(String(400), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    analises: Mapped[list[AnaliseModelo]] = relationship(back_populates="modelo")

    __table_args__ = (
        UniqueConstraint("algoritmo", "versao", name="uq_modelo_algoritmo_versao"),
    )


class AnaliseModelo(Base):
    __tablename__ = "analise_modelo"

    id_analise: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_acesso: Mapped[int] = mapped_column(
        ForeignKey("registro_acesso.id_acesso", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_modelo: Mapped[int] = mapped_column(
        ForeignKey("modelo_deteccao.id_modelo", ondelete="RESTRICT"), nullable=False, index=True
    )
    score_anomalia: Mapped[float] = mapped_column(Float, nullable=False)
    classificacao: Mapped[str] = mapped_column(String(10), nullable=False)
    tempo_processamento_ms: Mapped[float] = mapped_column(Float, nullable=False)
    data_processamento: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    acesso: Mapped[RegistroAcesso] = relationship(back_populates="analises")
    modelo: Mapped[ModeloDeteccao] = relationship(back_populates="analises")
    alerta: Mapped[Alerta | None] = relationship(back_populates="analise", uselist=False)

    __table_args__ = (
        UniqueConstraint("id_acesso", "id_modelo", name="uq_analise_acesso_modelo"),
        CheckConstraint(
            "classificacao IN ('NORMAL','ANOMALO')",
            name="analise_modelo_classificacao_check",
        ),
        CheckConstraint(
            "tempo_processamento_ms >= 0",
            name="analise_modelo_tempo_check",
        ),
    )


class Alerta(Base):
    __tablename__ = "alerta"

    id_alerta: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_analise: Mapped[int] = mapped_column(
        ForeignKey("analise_modelo.id_analise", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
        index=True,
    )
    nivel: Mapped[str] = mapped_column(String(12), nullable=False)
    mensagem: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="NOVO", index=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    analise: Mapped[AnaliseModelo] = relationship(back_populates="alerta")

    __table_args__ = (
        CheckConstraint(
            "nivel IN ('BAIXO','MEDIO','ALTO','CRITICO')",
            name="alerta_nivel_check",
        ),
        CheckConstraint(
            "status IN ('NOVO','EM_ANALISE','CONFIRMADO','DESCARTADO')",
            name="alerta_status_check",
        ),
    )
