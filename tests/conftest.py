import os
from datetime import date, time
from types import SimpleNamespace

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["AUTO_CREATE_SCHEMA"] = "true"
os.environ["MODEL_DIR"] = "artifacts/test-models"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event

import app.models  # noqa: E402,F401
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import (  # noqa: E402
    Alerta,
    AnaliseModelo,
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    Local,
    ModeloDeteccao,
    PerfilAcesso,
    PermissaoAcesso,
    PermissaoDia,
    Pessoa,
    PontoAcesso,
    RegistroAcesso,
    UnidadeOrganizacional,
    Vinculo,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


DELETE_ORDER = (
    Alerta,
    AnaliseModelo,
    RegistroAcesso,
    ModeloDeteccao,
    PermissaoDia,
    PermissaoAcesso,
    LeitorRFID,
    PontoAcesso,
    CartaoRFID,
    Vinculo,
    AreaAcesso,
    Local,
    PerfilAcesso,
    Pessoa,
    UnidadeOrganizacional,
)


@pytest.fixture(scope="session", autouse=True)
def create_schema():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clear_data():
    with SessionLocal() as session:
        for model in DELETE_ORDER:
            session.execute(delete(model))
        session.commit()
    yield


@pytest.fixture()
def db():
    with SessionLocal() as session:
        yield session
        session.rollback()


@pytest.fixture()
def client():
    # Import tardio: garante que as variáveis do banco de teste já foram definidas.
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def access_scenario(db):
    local = Local(
        nome="Campus de Testes",
        tipo_local="CAMPUS",
        endereco="Rua dos Testes, 100",
        cidade="Cornélio Procópio",
    )
    unidade = UnidadeOrganizacional(
        nome="Departamento de Computação",
        tipo_unidade="DEPARTAMENTO",
        descricao="Unidade usada pelos testes",
    )
    corredor = AreaAcesso(
        local=local,
        nome="Corredor Bloco B",
        tipo_area="CORREDOR",
        nivel_restricao=1,
        hora_inicio=time(0, 0),
        hora_fim=time(23, 59, 59),
    )
    laboratorio = AreaAcesso(
        local=local,
        unidade=unidade,
        nome="Laboratório de Redes",
        tipo_area="LABORATORIO",
        nivel_restricao=3,
        hora_inicio=time(0, 0),
        hora_fim=time(23, 59, 59),
    )
    restrita = AreaAcesso(
        local=local,
        unidade=unidade,
        nome="Sala de Servidores",
        tipo_area="CPD",
        nivel_restricao=5,
        hora_inicio=time(0, 0),
        hora_fim=time(23, 59, 59),
    )

    ponto_laboratorio = PontoAcesso(
        area_origem=corredor,
        area_destino=laboratorio,
        nome="Porta do Laboratório",
        tipo="PORTA",
        sentido_controlado="BIDIRECIONAL",
    )
    leitor_laboratorio = LeitorRFID(
        ponto=ponto_laboratorio,
        identificador="LAB-ENTRADA-01",
        lado="ORIGEM",
    )
    ponto_restrito = PontoAcesso(
        area_origem=corredor,
        area_destino=restrita,
        nome="Porta da Sala de Servidores",
        tipo="PORTA",
        sentido_controlado="BIDIRECIONAL",
    )
    leitor_restrito = LeitorRFID(
        ponto=ponto_restrito,
        identificador="CPD-ENTRADA-01",
        lado="ORIGEM",
    )

    perfil = PerfilAcesso(
        nome="Estudante de Laboratório",
        descricao="Acesso ao laboratório durante os dias cadastrados",
    )
    permissao = PermissaoAcesso(
        perfil=perfil,
        area=laboratorio,
        hora_inicio=time(8, 0),
        hora_fim=time(18, 0),
        dias=[
            PermissaoDia(dia_semana=dia)
            for dia in ("SEGUNDA", "TERCA", "QUARTA", "QUINTA", "SEXTA")
        ],
    )
    pessoa = Pessoa(
        nome="Pessoa de Teste",
        documento="DOC-TESTE-001",
        email="pessoa.teste@example.com",
    )
    vinculo = Vinculo(
        pessoa=pessoa,
        unidade=unidade,
        perfil=perfil,
        tipo_vinculo="ESTUDANTE",
        papel_funcao="Discente",
        data_inicio=date(2026, 1, 1),
        status="ATIVO",
    )
    cartao = CartaoRFID(pessoa=pessoa, codigo_tag="RFID-TESTE-001")

    db.add_all(
        [
            local,
            unidade,
            corredor,
            laboratorio,
            restrita,
            ponto_laboratorio,
            leitor_laboratorio,
            ponto_restrito,
            leitor_restrito,
            perfil,
            permissao,
            pessoa,
            vinculo,
            cartao,
        ]
    )
    db.commit()

    return SimpleNamespace(
        local=local,
        unidade=unidade,
        corredor=corredor,
        laboratorio=laboratorio,
        restrita=restrita,
        ponto_laboratorio=ponto_laboratorio,
        leitor_laboratorio=leitor_laboratorio,
        ponto_restrito=ponto_restrito,
        leitor_restrito=leitor_restrito,
        perfil=perfil,
        permissao=permissao,
        pessoa=pessoa,
        vinculo=vinculo,
        cartao=cartao,
    )
