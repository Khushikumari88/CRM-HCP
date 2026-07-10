from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.hcp import HCP
from app.schemas.hcp import HCPCreate, HCPListResponse, HCPResponse

router = APIRouter(prefix="/api/hcps", tags=["HCPs"])


@router.get("", response_model=HCPListResponse)
def list_hcps(
    q: str | None = Query(None, description="Search by name, specialty, institution, NPI"),
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(HCP)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            (HCP.first_name.ilike(pattern))
            | (HCP.last_name.ilike(pattern))
            | (HCP.specialty.ilike(pattern))
            | (HCP.institution.ilike(pattern))
            | (HCP.npi.ilike(pattern))
        )
    total = query.count()
    items = query.order_by(HCP.last_name, HCP.first_name).offset(skip).limit(limit).all()
    return HCPListResponse(items=items, total=total)


@router.get("/{hcp_id}", response_model=HCPResponse)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp


@router.post("", response_model=HCPResponse, status_code=201)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp
