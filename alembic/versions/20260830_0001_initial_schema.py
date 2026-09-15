"""Cria o esquema inicial do protótipo RFID.

Revision ID: 20260830_0001
Revises:
Create Date: 2026-08-30
"""

import sqlalchemy as sa

from alembic import op

revision = "20260830_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "setor",
        sa.Column("id_setor", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False, unique=True),
        sa.Column("descricao", sa.Text()),
    )
    op.create_table(
        "local_acesso",
        sa.Column("id_local", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(140), nullable=False, unique=True),
        sa.Column("descricao", sa.Text()),
        sa.Column("nivel_restricao", sa.Integer(), nullable=False),
        sa.Column("hora_inicio", sa.Time(), nullable=False),
        sa.Column("hora_fim", sa.Time(), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "nivel_restricao BETWEEN 1 AND 5",
            name="local_acesso_nivel_restricao_check",
        ),
    )
    op.create_table(
        "modelo_deteccao",
        sa.Column("id_modelo", sa.Integer(), primary_key=True),
        sa.Column("algoritmo", sa.String(80), nullable=False),
        sa.Column("versao", sa.String(40), nullable=False),
        sa.Column("hiperparametros", sa.JSON(), nullable=False),
        sa.Column("metricas", sa.JSON(), nullable=False),
        sa.Column("limiar_anomalia", sa.Float(), nullable=False),
        sa.Column("data_treinamento", sa.DateTime(timezone=True), nullable=False),
        sa.Column("artifact_path", sa.String(400), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("algoritmo", "versao", name="uq_modelo_algoritmo_versao"),
    )
    op.create_index("ix_modelo_deteccao_ativo", "modelo_deteccao", ["ativo"])
    op.create_table(
        "funcionario",
        sa.Column("id_funcionario", sa.Integer(), primary_key=True),
        sa.Column("id_setor", sa.Integer(), sa.ForeignKey("setor.id_setor"), nullable=False),
        sa.Column("nome", sa.String(160), nullable=False),
        sa.Column("cargo", sa.String(120), nullable=False),
        sa.Column("horario_inicio", sa.Time(), nullable=False),
        sa.Column("horario_fim", sa.Time(), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_funcionario_id_setor", "funcionario", ["id_setor"])
    op.create_table(
        "cartao_rfid",
        sa.Column("id_cartao", sa.Integer(), primary_key=True),
        sa.Column(
            "id_funcionario",
            sa.Integer(),
            sa.ForeignKey("funcionario.id_funcionario"),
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
    op.create_index("ix_cartao_rfid_id_funcionario", "cartao_rfid", ["id_funcionario"])
    op.create_index("ix_cartao_rfid_codigo_tag", "cartao_rfid", ["codigo_tag"], unique=True)
    op.create_table(
        "leitor_rfid",
        sa.Column("id_leitor", sa.Integer(), primary_key=True),
        sa.Column("id_local", sa.Integer(), sa.ForeignKey("local_acesso.id_local"), nullable=False),
        sa.Column("identificador", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("ultimo_ping", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('ATIVO','INATIVO','MANUTENCAO')",
            name="leitor_rfid_status_check",
        ),
    )
    op.create_index("ix_leitor_rfid_id_local", "leitor_rfid", ["id_local"])
    op.create_index("ix_leitor_rfid_identificador", "leitor_rfid", ["identificador"], unique=True)
    op.create_table(
        "permissao_acesso",
        sa.Column("id_permissao", sa.Integer(), primary_key=True),
        sa.Column(
            "id_funcionario",
            sa.Integer(),
            sa.ForeignKey("funcionario.id_funcionario"),
            nullable=False,
        ),
        sa.Column("id_local", sa.Integer(), sa.ForeignKey("local_acesso.id_local"), nullable=False),
        sa.Column("dias_semana", sa.String(20), nullable=False),
        sa.Column("hora_inicio", sa.Time(), nullable=False),
        sa.Column("hora_fim", sa.Time(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.UniqueConstraint("id_funcionario", "id_local", name="uq_permissao_funcionario_local"),
        sa.CheckConstraint(
            "status IN ('ATIVA','SUSPENSA','ENCERRADA')",
            name="permissao_acesso_status_check",
        ),
    )
    op.create_index("ix_permissao_acesso_id_funcionario", "permissao_acesso", ["id_funcionario"])
    op.create_index("ix_permissao_acesso_id_local", "permissao_acesso", ["id_local"])
    op.create_table(
        "registro_acesso",
        sa.Column("id_acesso", sa.Integer(), primary_key=True),
        sa.Column("id_cartao", sa.Integer(), sa.ForeignKey("cartao_rfid.id_cartao"), nullable=False),
        sa.Column("id_leitor", sa.Integer(), sa.ForeignKey("leitor_rfid.id_leitor"), nullable=False),
        sa.Column("data_hora", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tipo_acesso", sa.String(10), nullable=False),
        sa.Column("resultado_leitura", sa.String(12), nullable=False),
        sa.Column("motivo_regra", sa.String(240), nullable=False),
        sa.Column("origem", sa.String(20), nullable=False),
        sa.Column("anomalia_esperada", sa.Boolean()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "tipo_acesso IN ('ENTRADA','SAIDA')",
            name="registro_acesso_tipo_acesso_check",
        ),
        sa.CheckConstraint(
            "resultado_leitura IN ('PERMITIDO','NEGADO')",
            name="registro_acesso_resultado_leitura_check",
        ),
    )
    op.create_index("ix_registro_acesso_id_cartao", "registro_acesso", ["id_cartao"])
    op.create_index("ix_registro_acesso_id_leitor", "registro_acesso", ["id_leitor"])
    op.create_index("ix_registro_acesso_data_hora", "registro_acesso", ["data_hora"])
    op.create_index("ix_registro_cartao_data", "registro_acesso", ["id_cartao", "data_hora"])
    op.create_table(
        "analise_modelo",
        sa.Column("id_analise", sa.Integer(), primary_key=True),
        sa.Column(
            "id_acesso",
            sa.Integer(),
            sa.ForeignKey("registro_acesso.id_acesso", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("id_modelo", sa.Integer(), sa.ForeignKey("modelo_deteccao.id_modelo"), nullable=False),
        sa.Column("score_anomalia", sa.Float(), nullable=False),
        sa.Column("classificacao", sa.String(10), nullable=False),
        sa.Column("tempo_processamento_ms", sa.Float(), nullable=False),
        sa.Column("data_processamento", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("id_acesso", "id_modelo", name="uq_analise_acesso_modelo"),
        sa.CheckConstraint(
            "classificacao IN ('NORMAL','ANOMALO')",
            name="analise_modelo_classificacao_check",
        ),
    )
    op.create_index("ix_analise_modelo_id_acesso", "analise_modelo", ["id_acesso"])
    op.create_index("ix_analise_modelo_id_modelo", "analise_modelo", ["id_modelo"])
    op.create_table(
        "alerta",
        sa.Column("id_alerta", sa.Integer(), primary_key=True),
        sa.Column(
            "id_acesso",
            sa.Integer(),
            sa.ForeignKey("registro_acesso.id_acesso", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "id_analise",
            sa.Integer(),
            sa.ForeignKey("analise_modelo.id_analise", ondelete="SET NULL"),
            unique=True,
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
    op.create_index("ix_alerta_id_acesso", "alerta", ["id_acesso"])
    op.create_index("ix_alerta_status", "alerta", ["status"])


def downgrade() -> None:
    op.drop_table("alerta")
    op.drop_table("analise_modelo")
    op.drop_table("registro_acesso")
    op.drop_table("permissao_acesso")
    op.drop_table("leitor_rfid")
    op.drop_table("cartao_rfid")
    op.drop_table("funcionario")
    op.drop_table("modelo_deteccao")
    op.drop_table("local_acesso")
    op.drop_table("setor")
