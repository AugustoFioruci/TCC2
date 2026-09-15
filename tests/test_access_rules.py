from datetime import date, datetime, time, timezone

from app.models import PerfilAcesso, PermissaoAcesso, PermissaoDia, Vinculo
from app.services.rules import evaluate_access_rules


def _moment(year: int, month: int, day: int, hour: int) -> datetime:
    return datetime(year, month, day, hour, tzinfo=timezone.utc)


def test_permissions_from_multiple_active_links_are_combined(db, access_scenario):
    denied = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_restrito,
        _moment(2026, 9, 14, 10),
    )
    assert denied.allowed is False
    assert denied.reason == "SEM_PERMISSAO_PARA_AREA"

    privileged_profile = PerfilAcesso(
        nome="Técnico terceirizado",
        descricao="Perfil adicional da mesma pessoa",
    )
    second_link = Vinculo(
        pessoa=access_scenario.pessoa,
        unidade=access_scenario.unidade,
        perfil=privileged_profile,
        tipo_vinculo="TERCEIRIZADO",
        papel_funcao="Técnico de infraestrutura",
        organizacao_origem="Prestadora Exemplo",
        data_inicio=date(2026, 8, 1),
        status="ATIVO",
    )
    restricted_permission = PermissaoAcesso(
        perfil=privileged_profile,
        area=access_scenario.restrita,
        hora_inicio=time(8, 0),
        hora_fim=time(18, 0),
        dias=[PermissaoDia(dia_semana="SEGUNDA")],
    )
    db.add_all([privileged_profile, second_link, restricted_permission])
    db.commit()
    db.expire_all()

    allowed = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_restrito,
        _moment(2026, 9, 14, 10),
    )
    assert allowed.allowed is True
    assert allowed.reason == "ACESSO_COMPATIVEL_COM_AS_REGRAS"
    assert {link.tipo_vinculo for link in access_scenario.pessoa.vinculos} == {
        "ESTUDANTE",
        "TERCEIRIZADO",
    }


def test_overnight_permission_uses_the_day_when_shift_starts(db, access_scenario):
    access_scenario.permissao.hora_inicio = time(22, 0)
    access_scenario.permissao.hora_fim = time(6, 0)
    access_scenario.permissao.dias = [PermissaoDia(dia_semana="SEGUNDA")]
    db.commit()
    db.expire_all()

    monday_night = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_laboratorio,
        _moment(2026, 9, 14, 23),
    )
    tuesday_early = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_laboratorio,
        _moment(2026, 9, 15, 2),
    )
    tuesday_night = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_laboratorio,
        _moment(2026, 9, 15, 23),
    )

    assert monday_night.allowed is True
    assert tuesday_early.allowed is True
    assert tuesday_night.allowed is False
    assert tuesday_night.reason == "FORA_DOS_DIAS_OU_HORARIOS_AUTORIZADOS"


def test_destination_area_operating_hours_are_enforced(db, access_scenario):
    access_scenario.laboratorio.hora_inicio = time(9, 0)
    access_scenario.laboratorio.hora_fim = time(17, 0)
    access_scenario.permissao.hora_inicio = time(0, 0)
    access_scenario.permissao.hora_fim = time(23, 59)
    db.commit()

    before_opening = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_laboratorio,
        _moment(2026, 9, 14, 8),
    )
    during_operation = evaluate_access_rules(
        db,
        access_scenario.cartao,
        access_scenario.leitor_laboratorio,
        _moment(2026, 9, 14, 10),
    )

    assert before_opening.allowed is False
    assert before_opening.reason == "AREA_FORA_DO_HORARIO_OPERACIONAL"
    assert during_operation.allowed is True
