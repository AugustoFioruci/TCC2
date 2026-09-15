from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Alerta, AnaliseModelo, ModeloDeteccao, RegistroAcesso
from app.schemas.contracts import DashboardStats

router = APIRouter(prefix="/stats", tags=["indicadores"])


@router.get("", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)) -> DashboardStats:
    total = db.scalar(select(func.count()).select_from(RegistroAcesso)) or 0
    permitted = db.scalar(
        select(func.count())
        .select_from(RegistroAcesso)
        .where(RegistroAcesso.resultado_leitura == "PERMITIDO")
    ) or 0
    denied = total - permitted
    total_alerts = db.scalar(select(func.count()).select_from(Alerta)) or 0
    new_alerts = db.scalar(
        select(func.count()).select_from(Alerta).where(Alerta.status == "NOVO")
    ) or 0
    anomalies = db.scalar(
        select(func.count(func.distinct(AnaliseModelo.id_acesso))).where(
            AnaliseModelo.classificacao == "ANOMALO"
        )
    ) or 0
    latency = db.scalar(select(func.avg(AnaliseModelo.tempo_processamento_ms)))
    active_models = db.scalars(
        select(ModeloDeteccao.algoritmo).where(ModeloDeteccao.ativo.is_(True))
    ).all()
    return DashboardStats(
        total_acessos=total,
        acessos_permitidos=permitted,
        acessos_negados=denied,
        total_alertas=total_alerts,
        alertas_novos=new_alerts,
        anomalias_modelo=anomalies,
        latencia_media_ms=round(float(latency), 3) if latency is not None else None,
        modelos_ativos=list(active_models),
    )
