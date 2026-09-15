from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models import (
    AreaAcesso,
    CartaoRFID,
    LeitorRFID,
    PerfilAcesso,
    PermissaoAcesso,
    RegistroAcesso,
    Vinculo,
)

WEEKDAYS = (
    "SEGUNDA",
    "TERCA",
    "QUARTA",
    "QUINTA",
    "SEXTA",
    "SABADO",
    "DOMINGO",
)


@dataclass(frozen=True)
class MovementContext:
    source_area: AreaAcesso | None
    destination_area: AreaAcesso | None
    direction: str

    @property
    def reference_area(self) -> AreaAcesso:
        area = self.destination_area or self.source_area
        if area is None:  # protegido também pelas constraints do banco
            raise ValueError("Ponto de acesso sem área de origem ou destino")
        return area


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str
    movement: MovementContext
    has_area_permission: bool


def resolve_movement(reader: LeitorRFID) -> MovementContext:
    if reader.lado == "ORIGEM":
        return MovementContext(
            source_area=reader.ponto.area_origem,
            destination_area=reader.ponto.area_destino,
            direction="ORIGEM_DESTINO",
        )
    return MovementContext(
        source_area=reader.ponto.area_destino,
        destination_area=reader.ponto.area_origem,
        direction="DESTINO_ORIGEM",
    )


def _active_links(db: Session, person_id: int, occurred_at: datetime) -> list[Vinculo]:
    current_date = occurred_at.date()
    statement = (
        select(Vinculo)
        .options(
            joinedload(Vinculo.perfil)
            .selectinload(PerfilAcesso.permissoes)
            .selectinload(PermissaoAcesso.dias),
            joinedload(Vinculo.unidade),
        )
        .where(
            Vinculo.id_pessoa == person_id,
            Vinculo.status == "ATIVO",
            Vinculo.data_inicio <= current_date,
            or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= current_date),
        )
    )
    return list(db.scalars(statement).unique().all())


def _permission_covers_moment(permission: PermissaoAcesso, occurred_at: datetime) -> bool:
    allowed_days = {item.dia_semana for item in permission.dias}
    current_time = occurred_at.timetz().replace(tzinfo=None)
    start = permission.hora_inicio
    end = permission.hora_fim

    if start <= end:
        return WEEKDAYS[occurred_at.weekday()] in allowed_days and start <= current_time <= end

    # Para turno noturno, o dia cadastrado é o dia em que o intervalo começa.
    if current_time >= start:
        reference_weekday = occurred_at.weekday()
    elif current_time <= end:
        reference_weekday = (occurred_at.weekday() - 1) % 7
    else:
        return False
    return WEEKDAYS[reference_weekday] in allowed_days


def _daily_window_covers_moment(start, end, occurred_at: datetime) -> bool:
    current_time = occurred_at.timetz().replace(tzinfo=None)
    if start <= end:
        return start <= current_time <= end
    return current_time >= start or current_time <= end


def _is_repeated_access(db: Session, card: CartaoRFID, occurred_at: datetime) -> bool:
    last_access = db.scalar(
        select(RegistroAcesso)
        .where(
            RegistroAcesso.id_cartao.in_(
                select(CartaoRFID.id_cartao).where(CartaoRFID.id_pessoa == card.id_pessoa)
            )
        )
        .order_by(desc(RegistroAcesso.data_hora))
        .limit(1)
    )
    if last_access is None:
        return False
    last_time = last_access.data_hora
    if last_time.tzinfo is None and occurred_at.tzinfo is not None:
        last_time = last_time.replace(tzinfo=occurred_at.tzinfo)
    delta = occurred_at - last_time
    window = timedelta(seconds=get_settings().repetition_window_seconds)
    return timedelta(0) <= delta < window


def evaluate_access_rules(
    db: Session,
    card: CartaoRFID | None,
    reader: LeitorRFID,
    occurred_at: datetime,
) -> AccessDecision:
    movement = resolve_movement(reader)
    reference_area = movement.reference_area

    if reader.status != "ATIVO":
        return AccessDecision(False, "LEITOR_INDISPONIVEL", movement, False)
    if reader.ponto.status != "ATIVO":
        return AccessDecision(False, "PONTO_ACESSO_INDISPONIVEL", movement, False)
    if (
        reader.ponto.sentido_controlado == "UNIDIRECIONAL"
        and reader.lado == "DESTINO"
    ):
        return AccessDecision(False, "SENTIDO_NAO_AUTORIZADO", movement, False)
    if not reference_area.ativo or not reference_area.local.ativo:
        return AccessDecision(False, "AREA_OU_LOCAL_INATIVO", movement, False)
    if (
        movement.source_area is not None
        and movement.destination_area is not None
        and movement.source_area.id_local != movement.destination_area.id_local
    ):
        return AccessDecision(False, "CONFIGURACAO_DE_AREAS_INVALIDA", movement, False)
    if card is None:
        return AccessDecision(False, "TAG_NAO_CADASTRADA", movement, False)
    if card.status != "ATIVO":
        return AccessDecision(False, "CARTAO_BLOQUEADO_OU_INATIVO", movement, False)

    links = [
        item
        for item in _active_links(db, card.id_pessoa, occurred_at)
        if item.perfil.ativo and (item.unidade is None or item.unidade.ativo)
    ]
    if not links:
        return AccessDecision(False, "PESSOA_SEM_VINCULO_ATIVO", movement, False)
    if _is_repeated_access(db, card, occurred_at):
        return AccessDecision(False, "REPETICAO_EM_INTERVALO_INFERIOR_A_60_SEGUNDOS", movement, False)

    # Movimentos para o ambiente externo são liberados para cartões com vínculo vigente.
    if movement.destination_area is None:
        return AccessDecision(True, "SAIDA_PARA_AMBIENTE_EXTERNO", movement, True)

    if not _daily_window_covers_moment(
        movement.destination_area.hora_inicio,
        movement.destination_area.hora_fim,
        occurred_at,
    ):
        return AccessDecision(False, "AREA_FORA_DO_HORARIO_OPERACIONAL", movement, False)

    destination_id = movement.destination_area.id_area
    area_permissions = [
        permission
        for link in links
        for permission in link.perfil.permissoes
        if permission.id_area == destination_id and permission.status == "ATIVA"
    ]
    if not area_permissions:
        return AccessDecision(False, "SEM_PERMISSAO_PARA_AREA", movement, False)
    if not any(_permission_covers_moment(permission, occurred_at) for permission in area_permissions):
        return AccessDecision(False, "FORA_DOS_DIAS_OU_HORARIOS_AUTORIZADOS", movement, True)

    return AccessDecision(True, "ACESSO_COMPATIVEL_COM_AS_REGRAS", movement, True)
