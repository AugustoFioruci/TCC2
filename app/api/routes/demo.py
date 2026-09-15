from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.contracts import DemoSeedResponse
from app.services.seed import seed_demo

router = APIRouter(prefix="/demo", tags=["demonstração"])


@router.post("/seed", response_model=DemoSeedResponse)
def create_demo_data(db: Session = Depends(get_db)) -> DemoSeedResponse:
    return seed_demo(db)
