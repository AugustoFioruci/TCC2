from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _run_alembic(database_url: str, *arguments: str) -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_migration_preserves_and_converts_legacy_data(tmp_path):
    database_path = tmp_path / "legacy.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    _run_alembic(database_url, "upgrade", "20260830_0001")

    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            INSERT INTO setor VALUES (1, 'TI', 'Tecnologia');
            INSERT INTO local_acesso VALUES
                (1, 'CPD', 'Sala restrita', 5, '00:00:00', '23:59:59', 1);
            INSERT INTO funcionario VALUES
                (1, 1, 'Maria Teste', 'Analista', '08:00:00', '18:00:00', 1);
            INSERT INTO cartao_rfid VALUES
                (1, 1, 'TAG-ANTIGA', 'ATIVO', '2025-01-01', NULL),
                (2, 1, 'TAG-NOVA', 'ATIVO', '2026-01-01', NULL);
            INSERT INTO leitor_rfid VALUES
                (1, 1, 'LEITOR-LEGADO', 'ATIVO', NULL);
            INSERT INTO permissao_acesso VALUES
                (1, 1, 1, '0,1,2,3,4', '08:00:00', '18:00:00', 'ATIVA');
            INSERT INTO modelo_deteccao VALUES
                (1, 'IsolationForest', 'legado', '{}', '{}', 0.1,
                 '2026-01-01T00:00:00+00:00', 'modelo-antigo.joblib', 1);
            INSERT INTO registro_acesso VALUES
                (1, 1, 1, '2026-01-05T10:00:00+00:00', 'ENTRADA',
                 'PERMITIDO', 'REGRA_ANTIGA', 'SIMULADOR', 0,
                 '2026-01-05T10:00:00+00:00');
            INSERT INTO analise_modelo VALUES
                (1, 1, 1, 0.9, 'ANOMALO', 1.5, '2026-01-05T10:00:01+00:00');
            INSERT INTO alerta VALUES
                (1, 1, NULL, 'ALTO', 'Negação determinística antiga', 'NOVO',
                 '2026-01-05T10:00:00+00:00'),
                (2, 1, 1, 'ALTO', 'Anomalia antiga', 'NOVO',
                 '2026-01-05T10:00:01+00:00');
            """
        )

    _run_alembic(database_url, "upgrade", "head")
    _run_alembic(database_url, "check")

    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM pessoa").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM vinculo").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM permissao_dia").fetchone()[0] == 5
        assert connection.execute(
            "SELECT codigo_tag_lido FROM registro_acesso WHERE id_acesso = 1"
        ).fetchone()[0] == "TAG-ANTIGA"
        active_cards = connection.execute(
            "SELECT id_cartao FROM cartao_rfid WHERE status = 'ATIVO'"
        ).fetchall()
        assert active_cards == [(2,)]
        assert connection.execute("SELECT COUNT(*) FROM alerta").fetchone()[0] == 1
        assert connection.execute("SELECT id_alerta FROM alerta").fetchone()[0] == 2
        assert connection.execute("SELECT COUNT(*) FROM alerta_legado").fetchone()[0] == 2
        assert connection.execute(
            "SELECT ativo FROM modelo_deteccao WHERE id_modelo = 1"
        ).fetchone()[0] == 0
        assert connection.execute(
            "SELECT ativo FROM modelo_deteccao_estado_legado WHERE id_modelo = 1"
        ).fetchone()[0] == 1
