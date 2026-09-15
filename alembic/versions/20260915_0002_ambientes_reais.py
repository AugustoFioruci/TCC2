"""Converte o protótipo para o modelo de ambientes reais sem perder o legado.

Revision ID: 20260915_0002
Revises: 20260830_0001
Create Date: 2026-09-15

As tabelas operacionais da revisão anterior são preservadas com o sufixo
_legado. Isso mantém inclusive os alertas determinísticos antigos, que não
podem ser convertidos em alertas de IA sem fabricar uma análise inexistente.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "20260915_0002"
down_revision = "20260830_0001"
branch_labels = None
depends_on = None


LEGACY_TABLES = (
    "setor",
    "funcionario",
    "local_acesso",
    "cartao_rfid",
    "permissao_acesso",
    "leitor_rfid",
    "registro_acesso",
    "analise_modelo",
    "alerta",
)

LEGACY_INDEXES = {
    "funcionario": ("ix_funcionario_id_setor",),
    "cartao_rfid": (
        "ix_cartao_rfid_id_funcionario",
        "ix_cartao_rfid_codigo_tag",
    ),
    "leitor_rfid": (
        "ix_leitor_rfid_id_local",
        "ix_leitor_rfid_identificador",
    ),
    "permissao_acesso": (
        "ix_permissao_acesso_id_funcionario",
        "ix_permissao_acesso_id_local",
    ),
    "registro_acesso": (
        "ix_registro_acesso_id_cartao",
        "ix_registro_acesso_id_leitor",
        "ix_registro_acesso_data_hora",
        "ix_registro_cartao_data",
    ),
    "analise_modelo": (
        "ix_analise_modelo_id_acesso",
        "ix_analise_modelo_id_modelo",
    ),
    "alerta": (
        "ix_alerta_id_acesso",
        "ix_alerta_status",
    ),
}

SAME_NAME_PRIMARY_KEYS = (
    "cartao_rfid",
    "permissao_acesso",
    "leitor_rfid",
    "registro_acesso",
    "analise_modelo",
    "alerta",
)


def _rename_legacy_schema() -> None:
    for table_name in LEGACY_TABLES:
        op.rename_table(table_name, f"{table_name}_legado")

    # Índices explícitos usam um namespace global no PostgreSQL/SQLite.
    # O snapshot histórico continua íntegro; apenas seus índices são retirados.
    for original_table, index_names in LEGACY_INDEXES.items():
        for index_name in index_names:
            op.drop_index(index_name, table_name=f"{original_table}_legado")

    if op.get_bind().dialect.name == "postgresql":
        for table_name in SAME_NAME_PRIMARY_KEYS:
            op.execute(
                sa.text(
                    f'ALTER TABLE "{table_name}_legado" '
                    f'RENAME CONSTRAINT "{table_name}_pkey" '
                    f'TO "{table_name}_legado_pkey"'
                )
            )
        op.execute(
            sa.text(
                'ALTER TABLE "analise_modelo_legado" '
                'RENAME CONSTRAINT "uq_analise_acesso_modelo" '
                'TO "uq_analise_acesso_modelo_legado"'
            )
        )


def _create_operational_schema() -> None:
    op.create_table(
        "pessoa",
        sa.Column("id_pessoa", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("documento", sa.String(80), unique=True),
        sa.Column("email", sa.String(180)),
    )
    op.create_table(
        "unidade_organizacional",
        sa.Column("id_unidade", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("tipo_unidade", sa.String(80), nullable=False),
        sa.Column("descricao", sa.Text()),
        sa.Column("ativo", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "local",
        sa.Column("id_local", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("tipo_local", sa.String(80), nullable=False),
        sa.Column("endereco", sa.String(240)),
        sa.Column("cidade", sa.String(120)),
        sa.Column("ativo", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "perfil_acesso",
        sa.Column("id_perfil", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(140), nullable=False, unique=True),
        sa.Column("descricao", sa.Text()),
        sa.Column("ativo", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "vinculo",
        sa.Column("id_vinculo", sa.Integer(), primary_key=True),
        sa.Column(
            "id_pessoa",
            sa.Integer(),
            sa.ForeignKey("pessoa.id_pessoa", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "id_unidade",
            sa.Integer(),
            sa.ForeignKey("unidade_organizacional.id_unidade", ondelete="RESTRICT"),
        ),
        sa.Column(
            "id_perfil",
            sa.Integer(),
            sa.ForeignKey("perfil_acesso.id_perfil", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("tipo_vinculo", sa.String(24), nullable=False),
        sa.Column("papel_funcao", sa.String(140), nullable=False),
        sa.Column("organizacao_origem", sa.String(180)),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_fim", sa.Date()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "tipo_vinculo IN ('FUNCIONARIO','TERCEIRIZADO','ESTUDANTE','VISITANTE')",
            name="vinculo_tipo_check",
        ),
        sa.CheckConstraint(
            "status IN ('ATIVO','SUSPENSO','ENCERRADO')",
            name="vinculo_status_check",
        ),
        sa.CheckConstraint(
            "data_fim IS NULL OR data_fim >= data_inicio",
            name="vinculo_periodo_check",
        ),
    )
    op.create_index("ix_vinculo_id_pessoa", "vinculo", ["id_pessoa"])
    op.create_index("ix_vinculo_id_unidade", "vinculo", ["id_unidade"])
    op.create_index("ix_vinculo_id_perfil", "vinculo", ["id_perfil"])
    op.create_index("ix_vinculo_status", "vinculo", ["status"])

    op.create_table(
        "cartao_rfid",
        sa.Column("id_cartao", sa.Integer(), primary_key=True),
        sa.Column(
            "id_pessoa",
            sa.Integer(),
            sa.ForeignKey("pessoa.id_pessoa", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("codigo_tag", sa.String(128), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("data_emissao", sa.Date(), nullable=False),
        sa.Column("data_bloqueio", sa.Date()),
        sa.CheckConstraint(
            "status IN ('ATIVO','BLOQUEADO','INATIVO')",
            name="cartao_rfid_status_check",
        ),
    )
    op.create_index("ix_cartao_rfid_id_pessoa", "cartao_rfid", ["id_pessoa"])
    op.create_index("ix_cartao_rfid_codigo_tag", "cartao_rfid", ["codigo_tag"], unique=True)
    op.create_index(
        "uq_cartao_rfid_pessoa_ativo",
        "cartao_rfid",
        ["id_pessoa"],
        unique=True,
        postgresql_where=sa.text("status = 'ATIVO'"),
        sqlite_where=sa.text("status = 'ATIVO'"),
    )

    op.create_table(
        "area_acesso",
        sa.Column("id_area", sa.Integer(), primary_key=True),
        sa.Column(
            "id_local",
            sa.Integer(),
            sa.ForeignKey("local.id_local", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "id_unidade",
            sa.Integer(),
            sa.ForeignKey("unidade_organizacional.id_unidade", ondelete="RESTRICT"),
        ),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("tipo_area", sa.String(80), nullable=False),
        sa.Column("nivel_restricao", sa.Integer(), nullable=False),
        sa.Column("hora_inicio", sa.Time(), nullable=False),
        sa.Column("hora_fim", sa.Time(), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("id_local", "nome", name="uq_area_acesso_local_nome"),
        sa.CheckConstraint(
            "nivel_restricao BETWEEN 1 AND 5",
            name="area_acesso_nivel_restricao_check",
        ),
    )
    op.create_index("ix_area_acesso_id_local", "area_acesso", ["id_local"])
    op.create_index("ix_area_acesso_id_unidade", "area_acesso", ["id_unidade"])

    op.create_table(
        "permissao_acesso",
        sa.Column("id_permissao", sa.Integer(), primary_key=True),
        sa.Column(
            "id_perfil",
            sa.Integer(),
            sa.ForeignKey("perfil_acesso.id_perfil", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "id_area",
            sa.Integer(),
            sa.ForeignKey("area_acesso.id_area", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("hora_inicio", sa.Time(), nullable=False),
        sa.Column("hora_fim", sa.Time(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "status IN ('ATIVA','SUSPENSA','ENCERRADA')",
            name="permissao_acesso_status_check",
        ),
    )
    op.create_index("ix_permissao_acesso_id_perfil", "permissao_acesso", ["id_perfil"])
    op.create_index("ix_permissao_acesso_id_area", "permissao_acesso", ["id_area"])

    op.create_table(
        "permissao_dia",
        sa.Column(
            "id_permissao",
            sa.Integer(),
            sa.ForeignKey("permissao_acesso.id_permissao", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("dia_semana", sa.String(12), primary_key=True),
        sa.CheckConstraint(
            "dia_semana IN ('SEGUNDA','TERCA','QUARTA','QUINTA','SEXTA','SABADO','DOMINGO')",
            name="permissao_dia_semana_check",
        ),
    )

    op.create_table(
        "ponto_acesso",
        sa.Column("id_ponto", sa.Integer(), primary_key=True),
        sa.Column(
            "id_area_origem",
            sa.Integer(),
            sa.ForeignKey("area_acesso.id_area", ondelete="RESTRICT"),
        ),
        sa.Column(
            "id_area_destino",
            sa.Integer(),
            sa.ForeignKey("area_acesso.id_area", ondelete="RESTRICT"),
        ),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("tipo", sa.String(60), nullable=False),
        sa.Column("sentido_controlado", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "id_area_origem IS NOT NULL OR id_area_destino IS NOT NULL",
            name="ponto_acesso_possui_area_check",
        ),
        sa.CheckConstraint(
            "id_area_origem IS NULL OR id_area_destino IS NULL "
            "OR id_area_origem <> id_area_destino",
            name="ponto_acesso_areas_distintas_check",
        ),
        sa.CheckConstraint(
            "sentido_controlado IN ('UNIDIRECIONAL','BIDIRECIONAL')",
            name="ponto_acesso_sentido_check",
        ),
        sa.CheckConstraint(
            "status IN ('ATIVO','INATIVO','MANUTENCAO')",
            name="ponto_acesso_status_check",
        ),
    )
    op.create_index("ix_ponto_acesso_id_area_origem", "ponto_acesso", ["id_area_origem"])
    op.create_index("ix_ponto_acesso_id_area_destino", "ponto_acesso", ["id_area_destino"])

    op.create_table(
        "leitor_rfid",
        sa.Column("id_leitor", sa.Integer(), primary_key=True),
        sa.Column(
            "id_ponto",
            sa.Integer(),
            sa.ForeignKey("ponto_acesso.id_ponto", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("identificador", sa.String(120), nullable=False),
        sa.Column("lado", sa.String(12), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("ultimo_ping", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "lado IN ('ORIGEM','DESTINO')",
            name="leitor_rfid_lado_check",
        ),
        sa.CheckConstraint(
            "status IN ('ATIVO','INATIVO','MANUTENCAO')",
            name="leitor_rfid_status_check",
        ),
    )
    op.create_index("ix_leitor_rfid_id_ponto", "leitor_rfid", ["id_ponto"])
    op.create_index("ix_leitor_rfid_identificador", "leitor_rfid", ["identificador"], unique=True)

    op.create_table(
        "registro_acesso",
        sa.Column("id_acesso", sa.Integer(), primary_key=True),
        sa.Column(
            "id_cartao",
            sa.Integer(),
            sa.ForeignKey("cartao_rfid.id_cartao", ondelete="RESTRICT"),
        ),
        sa.Column(
            "id_leitor",
            sa.Integer(),
            sa.ForeignKey("leitor_rfid.id_leitor", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("codigo_tag_lido", sa.String(128), nullable=False),
        sa.Column("data_hora", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tipo_acesso", sa.String(20), nullable=False),
        sa.Column("resultado_leitura", sa.String(12), nullable=False),
        sa.Column("motivo_regra", sa.String(240), nullable=False),
        sa.Column("origem", sa.String(20), nullable=False),
        sa.Column("anomalia_esperada", sa.Boolean()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "tipo_acesso IN ('ENTRADA','SAIDA','ORIGEM_DESTINO','DESTINO_ORIGEM')",
            name="registro_acesso_tipo_acesso_check",
        ),
        sa.CheckConstraint(
            "resultado_leitura IN ('PERMITIDO','NEGADO')",
            name="registro_acesso_resultado_leitura_check",
        ),
        sa.CheckConstraint(
            "origem IN ('SIMULADOR','RFID','API')",
            name="registro_acesso_origem_check",
        ),
    )
    op.create_index("ix_registro_acesso_id_cartao", "registro_acesso", ["id_cartao"])
    op.create_index("ix_registro_acesso_id_leitor", "registro_acesso", ["id_leitor"])
    op.create_index("ix_registro_acesso_codigo_tag_lido", "registro_acesso", ["codigo_tag_lido"])
    op.create_index("ix_registro_acesso_data_hora", "registro_acesso", ["data_hora"])
    op.create_index("ix_registro_cartao_data", "registro_acesso", ["id_cartao", "data_hora"])
    op.create_index("ix_registro_tag_data", "registro_acesso", ["codigo_tag_lido", "data_hora"])

    op.create_table(
        "analise_modelo",
        sa.Column("id_analise", sa.Integer(), primary_key=True),
        sa.Column(
            "id_acesso",
            sa.Integer(),
            sa.ForeignKey("registro_acesso.id_acesso", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "id_modelo",
            sa.Integer(),
            sa.ForeignKey("modelo_deteccao.id_modelo", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("score_anomalia", sa.Float(), nullable=False),
        sa.Column("classificacao", sa.String(10), nullable=False),
        sa.Column("tempo_processamento_ms", sa.Float(), nullable=False),
        sa.Column("data_processamento", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("id_acesso", "id_modelo", name="uq_analise_acesso_modelo"),
        sa.CheckConstraint(
            "classificacao IN ('NORMAL','ANOMALO')",
            name="analise_modelo_classificacao_check",
        ),
        sa.CheckConstraint("tempo_processamento_ms >= 0", name="analise_modelo_tempo_check"),
    )
    op.create_index("ix_analise_modelo_id_acesso", "analise_modelo", ["id_acesso"])
    op.create_index("ix_analise_modelo_id_modelo", "analise_modelo", ["id_modelo"])

    op.create_table(
        "alerta",
        sa.Column("id_alerta", sa.Integer(), primary_key=True),
        sa.Column(
            "id_analise",
            sa.Integer(),
            sa.ForeignKey("analise_modelo.id_analise", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("nivel", sa.String(12), nullable=False),
        sa.Column("mensagem", sa.String(500), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("data_hora", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "nivel IN ('BAIXO','MEDIO','ALTO','CRITICO')",
            name="alerta_nivel_check",
        ),
        sa.CheckConstraint(
            "status IN ('NOVO','EM_ANALISE','CONFIRMADO','DESCARTADO')",
            name="alerta_status_check",
        ),
    )
    op.create_index("ix_alerta_id_analise", "alerta", ["id_analise"], unique=True)
    op.create_index("ix_alerta_status", "alerta", ["status"])


def _rows(table_name: str) -> list[dict[str, Any]]:
    result = op.get_bind().execute(sa.text(f'SELECT * FROM "{table_name}"'))
    return [dict(row) for row in result.mappings()]


def _execute_many(statement: str, rows: list[dict[str, Any]]) -> None:
    if rows:
        op.get_bind().execute(sa.text(statement), rows)


def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()


def _migrate_data() -> None:
    sectors = _rows("setor_legado")
    employees = _rows("funcionario_legado")
    legacy_areas = _rows("local_acesso_legado")
    cards = _rows("cartao_rfid_legado")
    permissions = _rows("permissao_acesso_legado")
    readers = _rows("leitor_rfid_legado")
    accesses = _rows("registro_acesso_legado")
    analyses = _rows("analise_modelo_legado")
    alerts = _rows("alerta_legado")

    _execute_many(
        """
        INSERT INTO unidade_organizacional
            (id_unidade, nome, tipo_unidade, descricao, ativo)
        VALUES
            (:id_unidade, :nome, :tipo_unidade, :descricao, :ativo)
        """,
        [
            {
                "id_unidade": row["id_setor"],
                "nome": row["nome"],
                "tipo_unidade": "SETOR",
                "descricao": row.get("descricao"),
                "ativo": True,
            }
            for row in sectors
        ],
    )

    if legacy_areas or readers or accesses:
        op.get_bind().execute(
            sa.text(
                """
                INSERT INTO local
                    (id_local, nome, tipo_local, endereco, cidade, ativo)
                VALUES
                    (1, :nome, 'INSTALACAO_MIGRADA', NULL, NULL, :ativo)
                """
            ),
            {"nome": "Instalação migrada do protótipo inicial", "ativo": True},
        )

    card_to_person = {row["id_cartao"]: row["id_funcionario"] for row in cards}
    earliest_access: dict[int, date] = {}
    for row in accesses:
        person_id = card_to_person.get(row["id_cartao"])
        occurred = _as_date(row.get("data_hora"))
        if person_id is not None and occurred is not None:
            current = earliest_access.get(person_id)
            if current is None or occurred < current:
                earliest_access[person_id] = occurred

    _execute_many(
        "INSERT INTO pessoa (id_pessoa, nome, documento, email) "
        "VALUES (:id_pessoa, :nome, NULL, NULL)",
        [{"id_pessoa": row["id_funcionario"], "nome": row["nome"]} for row in employees],
    )
    _execute_many(
        """
        INSERT INTO perfil_acesso (id_perfil, nome, descricao, ativo)
        VALUES (:id_perfil, :nome, :descricao, :ativo)
        """,
        [
            {
                "id_perfil": row["id_funcionario"],
                "nome": (f"Perfil legado {row['id_funcionario']} - {row['nome']}")[:140],
                "descricao": (
                    "Perfil individual criado pela migração. "
                    f"Horário antigo do funcionário: {row['horario_inicio']} a "
                    f"{row['horario_fim']}."
                ),
                "ativo": bool(row["ativo"]),
            }
            for row in employees
        ],
    )

    today = date.today()
    _execute_many(
        """
        INSERT INTO vinculo
            (id_vinculo, id_pessoa, id_unidade, id_perfil, tipo_vinculo,
             papel_funcao, organizacao_origem, data_inicio, data_fim, status)
        VALUES
            (:id_vinculo, :id_pessoa, :id_unidade, :id_perfil, :tipo_vinculo,
             :papel_funcao, NULL, :data_inicio, :data_fim, :status)
        """,
        [
            {
                "id_vinculo": row["id_funcionario"],
                "id_pessoa": row["id_funcionario"],
                "id_unidade": row["id_setor"],
                "id_perfil": row["id_funcionario"],
                "tipo_vinculo": "FUNCIONARIO",
                "papel_funcao": row["cargo"],
                "data_inicio": earliest_access.get(row["id_funcionario"], today),
                "data_fim": (
                    None
                    if row["ativo"]
                    else max(earliest_access.get(row["id_funcionario"], today), today)
                ),
                "status": "ATIVO" if row["ativo"] else "ENCERRADO",
            }
            for row in employees
        ],
    )

    normalized_analyses = [
        {
            **row,
            "tempo_processamento_ms": max(
                0.0, float(row["tempo_processamento_ms"])
            ),
        }
        for row in analyses
    ]
    _execute_many(
        """
        INSERT INTO area_acesso
            (id_area, id_local, id_unidade, nome, tipo_area, nivel_restricao,
             hora_inicio, hora_fim, ativo)
        VALUES
            (:id_area, 1, NULL, :nome, 'AREA_LEGADA', :nivel_restricao,
             :hora_inicio, :hora_fim, :ativo)
        """,
        [
            {
                "id_area": row["id_local"],
                "nome": row["nome"],
                "nivel_restricao": row["nivel_restricao"],
                "hora_inicio": row["hora_inicio"],
                "hora_fim": row["hora_fim"],
                "ativo": row["ativo"],
            }
            for row in legacy_areas
        ],
    )

    active_by_person: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in cards:
        if row["status"] == "ATIVO":
            active_by_person[row["id_funcionario"]].append(row)
    kept_active_ids: set[int] = set()
    for person_cards in active_by_person.values():
        selected = max(
            person_cards,
            key=lambda item: (
                _as_date(item.get("data_emissao")) or date.min,
                item["id_cartao"],
            ),
        )
        kept_active_ids.add(selected["id_cartao"])

    _execute_many(
        """
        INSERT INTO cartao_rfid
            (id_cartao, id_pessoa, codigo_tag, status, data_emissao, data_bloqueio)
        VALUES
            (:id_cartao, :id_pessoa, :codigo_tag, :status, :data_emissao, :data_bloqueio)
        """,
        [
            {
                "id_cartao": row["id_cartao"],
                "id_pessoa": row["id_funcionario"],
                "codigo_tag": row["codigo_tag"],
                "status": (
                    "INATIVO"
                    if row["status"] == "ATIVO" and row["id_cartao"] not in kept_active_ids
                    else row["status"]
                ),
                "data_emissao": row["data_emissao"],
                "data_bloqueio": row.get("data_bloqueio"),
            }
            for row in cards
        ],
    )

    permission_rows: list[dict[str, Any]] = []
    permission_days: list[dict[str, Any]] = []
    day_map = {
        "0": "SEGUNDA",
        "1": "TERCA",
        "2": "QUARTA",
        "3": "QUINTA",
        "4": "SEXTA",
        "5": "SABADO",
        "6": "DOMINGO",
        "SEGUNDA": "SEGUNDA",
        "TERCA": "TERCA",
        "QUARTA": "QUARTA",
        "QUINTA": "QUINTA",
        "SEXTA": "SEXTA",
        "SABADO": "SABADO",
        "DOMINGO": "DOMINGO",
    }
    for row in permissions:
        days = {
            day_map[item.strip().upper()]
            for item in str(row.get("dias_semana") or "").split(",")
            if item.strip().upper() in day_map
        }
        status_value = row["status"]
        if status_value == "ATIVA" and not days:
            status_value = "SUSPENSA"
        permission_rows.append(
            {
                "id_permissao": row["id_permissao"],
                "id_perfil": row["id_funcionario"],
                "id_area": row["id_local"],
                "hora_inicio": row["hora_inicio"],
                "hora_fim": row["hora_fim"],
                "status": status_value,
            }
        )
        permission_days.extend(
            {"id_permissao": row["id_permissao"], "dia_semana": day}
            for day in sorted(days)
        )
    _execute_many(
        """
        INSERT INTO permissao_acesso
            (id_permissao, id_perfil, id_area, hora_inicio, hora_fim, status)
        VALUES
            (:id_permissao, :id_perfil, :id_area, :hora_inicio, :hora_fim, :status)
        """,
        permission_rows,
    )
    _execute_many(
        "INSERT INTO permissao_dia (id_permissao, dia_semana) "
        "VALUES (:id_permissao, :dia_semana)",
        permission_days,
    )

    _execute_many(
        """
        INSERT INTO ponto_acesso
            (id_ponto, id_area_origem, id_area_destino, nome, tipo,
             sentido_controlado, status)
        VALUES
            (:id_ponto, NULL, :id_area_destino, :nome, 'PONTO_LEGADO',
             'BIDIRECIONAL', :status)
        """,
        [
            {
                "id_ponto": row["id_leitor"],
                "id_area_destino": row["id_local"],
                "nome": (f"Ponto migrado - {row['identificador']}")[:160],
                "status": row["status"],
            }
            for row in readers
        ],
    )
    _execute_many(
        """
        INSERT INTO leitor_rfid
            (id_leitor, id_ponto, identificador, lado, status, ultimo_ping)
        VALUES
            (:id_leitor, :id_ponto, :identificador, 'ORIGEM', :status, :ultimo_ping)
        """,
        [
            {
                "id_leitor": row["id_leitor"],
                "id_ponto": row["id_leitor"],
                "identificador": row["identificador"],
                "status": row["status"],
                "ultimo_ping": row.get("ultimo_ping"),
            }
            for row in readers
        ],
    )

    tag_by_card = {row["id_cartao"]: row["codigo_tag"] for row in cards}
    _execute_many(
        """
        INSERT INTO registro_acesso
            (id_acesso, id_cartao, id_leitor, codigo_tag_lido, data_hora,
             tipo_acesso, resultado_leitura, motivo_regra, origem,
             anomalia_esperada, criado_em)
        VALUES
            (:id_acesso, :id_cartao, :id_leitor, :codigo_tag_lido, :data_hora,
             :tipo_acesso, :resultado_leitura, :motivo_regra, :origem,
             :anomalia_esperada, :criado_em)
        """,
        [
            {
                "id_acesso": row["id_acesso"],
                "id_cartao": row["id_cartao"],
                "id_leitor": row["id_leitor"],
                "codigo_tag_lido": tag_by_card.get(
                    row["id_cartao"], f"LEGADO-{row['id_cartao']}"
                ),
                "data_hora": row["data_hora"],
                "tipo_acesso": row["tipo_acesso"],
                "resultado_leitura": row["resultado_leitura"],
                "motivo_regra": row["motivo_regra"],
                "origem": (
                    row["origem"]
                    if row["origem"] in {"SIMULADOR", "RFID", "API"}
                    else "API"
                ),
                "anomalia_esperada": row.get("anomalia_esperada"),
                "criado_em": row["criado_em"],
            }
            for row in accesses
        ],
    )
    _execute_many(
        """
        INSERT INTO analise_modelo
            (id_analise, id_acesso, id_modelo, score_anomalia, classificacao,
             tempo_processamento_ms, data_processamento)
        VALUES
            (:id_analise, :id_acesso, :id_modelo, :score_anomalia, :classificacao,
             :tempo_processamento_ms, :data_processamento)
        """,
        normalized_analyses,
    )

    analysis_ids = {row["id_analise"] for row in analyses}
    _execute_many(
        """
        INSERT INTO alerta
            (id_alerta, id_analise, nivel, mensagem, status, data_hora)
        VALUES
            (:id_alerta, :id_analise, :nivel, :mensagem, :status, :data_hora)
        """,
        [
            {
                "id_alerta": row["id_alerta"],
                "id_analise": row["id_analise"],
                "nivel": row["nivel"],
                "mensagem": row["mensagem"],
                "status": row["status"],
                "data_hora": row["data_hora"],
            }
            for row in alerts
            if row.get("id_analise") in analysis_ids
        ],
    )


def _preserve_and_disable_old_models() -> None:
    models = _rows("modelo_deteccao")
    if not models:
        return
    op.create_table(
        "modelo_deteccao_estado_legado",
        sa.Column(
            "id_modelo",
            sa.Integer(),
            sa.ForeignKey("modelo_deteccao.id_modelo", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("ativo", sa.Boolean(), nullable=False),
    )
    _execute_many(
        "INSERT INTO modelo_deteccao_estado_legado (id_modelo, ativo) "
        "VALUES (:id_modelo, :ativo)",
        [{"id_modelo": row["id_modelo"], "ativo": bool(row["ativo"])} for row in models],
    )
    op.get_bind().execute(sa.text("UPDATE modelo_deteccao SET ativo = :ativo"), {"ativo": False})


def _reset_postgresql_sequences() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table_name, id_column in (
        ("pessoa", "id_pessoa"),
        ("unidade_organizacional", "id_unidade"),
        ("local", "id_local"),
        ("perfil_acesso", "id_perfil"),
        ("vinculo", "id_vinculo"),
        ("cartao_rfid", "id_cartao"),
        ("area_acesso", "id_area"),
        ("permissao_acesso", "id_permissao"),
        ("ponto_acesso", "id_ponto"),
        ("leitor_rfid", "id_leitor"),
        ("registro_acesso", "id_acesso"),
        ("analise_modelo", "id_analise"),
        ("alerta", "id_alerta"),
    ):
        op.execute(
            sa.text(
                f"""
                SELECT setval(
                    pg_get_serial_sequence('{table_name}', '{id_column}'),
                    COALESCE((SELECT MAX({id_column}) FROM {table_name}), 1),
                    EXISTS(SELECT 1 FROM {table_name})
                )
                """
            )
        )


def upgrade() -> None:
    _rename_legacy_schema()
    _create_operational_schema()
    _migrate_data()
    _preserve_and_disable_old_models()
    _reset_postgresql_sequences()


def _has_post_migration_data() -> bool:
    checks = (
        ("pessoa", "funcionario_legado", "id_pessoa", "id_funcionario"),
        ("cartao_rfid", "cartao_rfid_legado", "id_cartao", "id_cartao"),
        ("registro_acesso", "registro_acesso_legado", "id_acesso", "id_acesso"),
        ("analise_modelo", "analise_modelo_legado", "id_analise", "id_analise"),
    )
    connection = op.get_bind()
    for current, legacy, current_id, legacy_id in checks:
        found = connection.execute(
            sa.text(
                f"""
                SELECT 1
                FROM "{current}" atual
                WHERE NOT EXISTS (
                    SELECT 1 FROM "{legacy}" antigo
                    WHERE antigo."{legacy_id}" = atual."{current_id}"
                )
                LIMIT 1
                """
            )
        ).first()
        if found is not None:
            return True
    return False


def _drop_operational_schema() -> None:
    for table_name in (
        "alerta",
        "analise_modelo",
        "registro_acesso",
        "leitor_rfid",
        "ponto_acesso",
        "permissao_dia",
        "permissao_acesso",
        "cartao_rfid",
        "vinculo",
        "area_acesso",
        "perfil_acesso",
        "local",
        "unidade_organizacional",
        "pessoa",
    ):
        op.drop_table(table_name)


def _restore_legacy_schema() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            sa.text(
                'ALTER TABLE "analise_modelo_legado" '
                'RENAME CONSTRAINT "uq_analise_acesso_modelo_legado" '
                'TO "uq_analise_acesso_modelo"'
            )
        )
        for table_name in SAME_NAME_PRIMARY_KEYS:
            op.execute(
                sa.text(
                    f'ALTER TABLE "{table_name}_legado" '
                    f'RENAME CONSTRAINT "{table_name}_legado_pkey" '
                    f'TO "{table_name}_pkey"'
                )
            )

    for table_name in reversed(LEGACY_TABLES):
        op.rename_table(f"{table_name}_legado", table_name)

    columns_by_index = {
        "ix_funcionario_id_setor": (["id_setor"], False),
        "ix_cartao_rfid_id_funcionario": (["id_funcionario"], False),
        "ix_cartao_rfid_codigo_tag": (["codigo_tag"], True),
        "ix_leitor_rfid_id_local": (["id_local"], False),
        "ix_leitor_rfid_identificador": (["identificador"], True),
        "ix_permissao_acesso_id_funcionario": (["id_funcionario"], False),
        "ix_permissao_acesso_id_local": (["id_local"], False),
        "ix_registro_acesso_id_cartao": (["id_cartao"], False),
        "ix_registro_acesso_id_leitor": (["id_leitor"], False),
        "ix_registro_acesso_data_hora": (["data_hora"], False),
        "ix_registro_cartao_data": (["id_cartao", "data_hora"], False),
        "ix_analise_modelo_id_acesso": (["id_acesso"], False),
        "ix_analise_modelo_id_modelo": (["id_modelo"], False),
        "ix_alerta_id_acesso": (["id_acesso"], False),
        "ix_alerta_status": (["status"], False),
    }
    for table_name, index_names in LEGACY_INDEXES.items():
        for index_name in index_names:
            columns, unique = columns_by_index[index_name]
            op.create_index(index_name, table_name, columns, unique=unique)


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    if "setor_legado" not in inspector.get_table_names():
        raise RuntimeError("Snapshot legado ausente; downgrade bloqueado para proteger dados.")
    if _has_post_migration_data():
        raise RuntimeError(
            "Há dados criados após a migração. Exporte-os antes de retornar à revisão 0001."
        )

    _drop_operational_schema()

    inspector = inspect(op.get_bind())
    if "modelo_deteccao_estado_legado" in inspector.get_table_names():
        op.execute(
            sa.text(
                """
                UPDATE modelo_deteccao
                SET ativo = (
                    SELECT estado.ativo
                    FROM modelo_deteccao_estado_legado estado
                    WHERE estado.id_modelo = modelo_deteccao.id_modelo
                )
                WHERE EXISTS (
                    SELECT 1
                    FROM modelo_deteccao_estado_legado estado
                    WHERE estado.id_modelo = modelo_deteccao.id_modelo
                )
                """
            )
        )
        op.drop_table("modelo_deteccao_estado_legado")

    _restore_legacy_schema()
