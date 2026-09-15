from __future__ import annotations

from datetime import date, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    Local,
    PerfilAcesso,
    PermissaoAcesso,
    PermissaoDia,
    Pessoa,
    PontoAcesso,
    UnidadeOrganizacional,
    Vinculo,
)
from app.schemas.contracts import DemoSeedResponse

DEMO_CARDS = {
    "FUNCIONARIO": "RFID-DEMO-FUNCIONARIO",
    "ESTUDANTE": "RFID-DEMO-ESTUDANTE",
    "TERCEIRIZADO": "RFID-DEMO-TERCEIRIZADO",
    "VISITANTE": "RFID-DEMO-VISITANTE",
}
DEMO_READERS = [
    "DEMO-PORTARIA-ENTRADA",
    "DEMO-PORTARIA-SAIDA",
    "DEMO-CPD-ENTRADA",
    "DEMO-CPD-SAIDA",
    "DEMO-LAB-ENTRADA",
    "DEMO-LAB-SAIDA",
]
ALL_DAYS = ("SEGUNDA", "TERCA", "QUARTA", "QUINTA", "SEXTA", "SABADO", "DOMINGO")
BUSINESS_DAYS = ("SEGUNDA", "TERCA", "QUARTA", "QUINTA", "SEXTA")


def _get_or_create(
    db: Session,
    model: type,
    filters: dict[str, Any],
    values: dict[str, Any] | None = None,
):
    row = db.scalar(select(model).filter_by(**filters))
    if row is not None:
        return row, False
    row = model(**filters, **(values or {}))
    db.add(row)
    db.flush()
    return row, True


def _ensure_permission(
    db: Session,
    *,
    profile: PerfilAcesso,
    area: AreaAcesso,
    start: time,
    end: time,
    days: tuple[str, ...],
) -> bool:
    permission, created = _get_or_create(
        db,
        PermissaoAcesso,
        {"id_perfil": profile.id_perfil, "id_area": area.id_area},
        {"hora_inicio": start, "hora_fim": end, "status": "ATIVA"},
    )
    changed = created
    if not created:
        permission.hora_inicio = start
        permission.hora_fim = end
        permission.status = "ATIVA"
    existing_days = set(
        db.scalars(
            select(PermissaoDia.dia_semana).where(
                PermissaoDia.id_permissao == permission.id_permissao
            )
        ).all()
    )
    for day in days:
        if day not in existing_days:
            db.add(PermissaoDia(id_permissao=permission.id_permissao, dia_semana=day))
            changed = True
    return changed


def seed_demo(db: Session) -> DemoSeedResponse:
    created_any = False

    site, created = _get_or_create(
        db,
        Local,
        {"nome": "Ambiente Demonstrativo TCC2"},
        {
            "tipo_local": "CAMPUS_EMPRESA",
            "endereco": "Instalação física de demonstração",
            "cidade": "Ambiente local",
            "ativo": True,
        },
    )
    created_any |= created

    units: dict[str, UnidadeOrganizacional] = {}
    for key, name, unit_type in (
        ("TI", "Tecnologia da Informação", "SETOR"),
        ("ACADEMICA", "Unidade Acadêmica", "DEPARTAMENTO"),
        ("SERVICOS", "Gestão de Serviços", "SETOR"),
        ("RECEPCAO", "Recepção e Visitantes", "SETOR"),
    ):
        units[key], created = _get_or_create(
            db,
            UnidadeOrganizacional,
            {"nome": f"{name} - Demo TCC2"},
            {"tipo_unidade": unit_type, "descricao": "Cenário demonstrativo", "ativo": True},
        )
        created_any |= created

    profiles: dict[str, PerfilAcesso] = {}
    for key, name in (
        ("FUNCIONARIO", "Funcionário de TI - Demo"),
        ("ESTUDANTE", "Estudante - Demo"),
        ("TERCEIRIZADO", "Terceirizado de manutenção - Demo"),
        ("VISITANTE", "Visitante acompanhado - Demo"),
    ):
        profiles[key], created = _get_or_create(
            db,
            PerfilAcesso,
            {"nome": name},
            {"descricao": f"Perfil para vínculo {key.lower()}", "ativo": True},
        )
        created_any |= created

    areas: dict[str, AreaAcesso] = {}
    for key, name, area_type, risk, unit_key in (
        ("CIRCULACAO", "Recepção e circulação", "COMUM", 1, "RECEPCAO"),
        ("CPD", "Centro de Processamento de Dados", "RESTRITA", 5, "TI"),
        ("LAB", "Laboratório de Ensino", "ACADEMICA", 3, "ACADEMICA"),
    ):
        areas[key], created = _get_or_create(
            db,
            AreaAcesso,
            {"id_local": site.id_local, "nome": name},
            {
                "id_unidade": units[unit_key].id_unidade,
                "tipo_area": area_type,
                "nivel_restricao": risk,
                "hora_inicio": time(0, 0),
                "hora_fim": time(23, 59, 59),
                "ativo": True,
            },
        )
        created_any |= created

    point_specs = {
        "PORTARIA": {
            "name": "Portaria principal",
            "source": None,
            "destination": areas["CIRCULACAO"].id_area,
            "type": "PORTA_EXTERNA",
        },
        "CPD": {
            "name": "Porta do CPD",
            "source": areas["CIRCULACAO"].id_area,
            "destination": areas["CPD"].id_area,
            "type": "PORTA_INTERNA",
        },
        "LAB": {
            "name": "Porta do laboratório",
            "source": areas["CIRCULACAO"].id_area,
            "destination": areas["LAB"].id_area,
            "type": "PORTA_INTERNA",
        },
    }
    points: dict[str, PontoAcesso] = {}
    for key, spec in point_specs.items():
        points[key], created = _get_or_create(
            db,
            PontoAcesso,
            {"nome": f"{spec['name']} - Demo TCC2"},
            {
                "id_area_origem": spec["source"],
                "id_area_destino": spec["destination"],
                "tipo": spec["type"],
                "sentido_controlado": "BIDIRECIONAL",
                "status": "ATIVO",
            },
        )
        created_any |= created

    reader_specs = (
        ("DEMO-PORTARIA-ENTRADA", "PORTARIA", "ORIGEM"),
        ("DEMO-PORTARIA-SAIDA", "PORTARIA", "DESTINO"),
        ("DEMO-CPD-ENTRADA", "CPD", "ORIGEM"),
        ("DEMO-CPD-SAIDA", "CPD", "DESTINO"),
        ("DEMO-LAB-ENTRADA", "LAB", "ORIGEM"),
        ("DEMO-LAB-SAIDA", "LAB", "DESTINO"),
    )
    for identifier, point_key, side in reader_specs:
        _, created = _get_or_create(
            db,
            LeitorRFID,
            {"identificador": identifier},
            {"id_ponto": points[point_key].id_ponto, "lado": side, "status": "ATIVO"},
        )
        created_any |= created

    person_specs = {
        "FUNCIONARIO": (
            "Marina Alves - Funcionária Demo",
            "DEMO-DOC-FUNCIONARIO",
            "Analista de Sistemas",
            "TI",
            None,
        ),
        "ESTUDANTE": (
            "Lucas Souza - Estudante Demo",
            "DEMO-DOC-ESTUDANTE",
            "Aluno de Engenharia",
            "ACADEMICA",
            None,
        ),
        "TERCEIRIZADO": (
            "Renata Lima - Terceirizada Demo",
            "DEMO-DOC-TERCEIRIZADO",
            "Técnica de Manutenção",
            "SERVICOS",
            "Prestadora Exemplo Ltda.",
        ),
        "VISITANTE": (
            "Carlos Mendes - Visitante Demo",
            "DEMO-DOC-VISITANTE",
            "Visitante",
            "RECEPCAO",
            "Visita previamente autorizada",
        ),
    }
    for kind, (name, document, role, unit_key, origin) in person_specs.items():
        person, created = _get_or_create(
            db,
            Pessoa,
            {"documento": document},
            {"nome": name, "email": None},
        )
        created_any |= created
        _, created = _get_or_create(
            db,
            Vinculo,
            {
                "id_pessoa": person.id_pessoa,
                "id_perfil": profiles[kind].id_perfil,
                "tipo_vinculo": kind,
            },
            {
                "id_unidade": units[unit_key].id_unidade,
                "papel_funcao": role,
                "organizacao_origem": origin,
                "data_inicio": date.today() - timedelta(days=30),
                "data_fim": None,
                "status": "ATIVO",
            },
        )
        created_any |= created
        _, created = _get_or_create(
            db,
            CartaoRFID,
            {"codigo_tag": DEMO_CARDS[kind]},
            {
                "id_pessoa": person.id_pessoa,
                "status": "ATIVO",
                "data_emissao": date.today() - timedelta(days=30),
            },
        )
        created_any |= created

    permission_specs = (
        ("FUNCIONARIO", "CIRCULACAO", time(0, 0), time(23, 59, 59), ALL_DAYS),
        ("FUNCIONARIO", "CPD", time(0, 0), time(23, 59, 59), ALL_DAYS),
        ("ESTUDANTE", "CIRCULACAO", time(6, 0), time(23, 0), BUSINESS_DAYS),
        ("ESTUDANTE", "LAB", time(7, 0), time(23, 0), BUSINESS_DAYS),
        ("TERCEIRIZADO", "CIRCULACAO", time(8, 0), time(18, 0), BUSINESS_DAYS),
        ("TERCEIRIZADO", "CPD", time(8, 0), time(18, 0), BUSINESS_DAYS),
        ("VISITANTE", "CIRCULACAO", time(8, 0), time(18, 0), BUSINESS_DAYS),
    )
    for profile_key, area_key, start, end, days in permission_specs:
        created_any |= _ensure_permission(
            db,
            profile=profiles[profile_key],
            area=areas[area_key],
            start=start,
            end=end,
            days=days,
        )

    db.commit()
    return DemoSeedResponse(
        mensagem=(
            "Cenário realista de demonstração cadastrado"
            if created_any
            else "Cenário de demonstração já estava cadastrado"
        ),
        codigo_tag_demo=DEMO_CARDS["FUNCIONARIO"],
        cartoes_demo=DEMO_CARDS,
        leitores=DEMO_READERS,
        criado=created_any,
    )
