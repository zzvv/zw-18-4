from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import CarRequest, DispatchOrder, User
from app.schemas.schemas import CarRequestOut, CarRequestCreate, CarRequestUpdate, CarRequestReview
from app.routers.auth import get_current_user, require_role

router = APIRouter()

def gen_request_no(db: Session) -> str:
    now = datetime.now()
    count = db.query(CarRequest).filter(CarRequest.created_at >= now.replace(hour=0, minute=0, second=0)).count()
    return f"CR{now.strftime('%Y%m%d')}{str(count + 1).zfill(4)}"

def gen_order_no(db: Session) -> str:
    now = datetime.now()
    count = db.query(DispatchOrder).filter(DispatchOrder.created_at >= now.replace(hour=0, minute=0, second=0)).count()
    return f"CC{now.strftime('%Y%m%d')}{str(count + 1).zfill(4)}"

def is_dispatcher(user: User) -> bool:
    return user.role in ("admin", "dispatcher")

@router.get("", response_model=List[CarRequestOut])
def list_requests(
    status: Optional[str] = None,
    mine: Optional[bool] = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(CarRequest).order_by(CarRequest.created_at.desc())
    if not is_dispatcher(current_user):
        q = q.filter(CarRequest.applicant_id == current_user.id)
    elif mine:
        q = q.filter(CarRequest.applicant_id == current_user.id)
    if status:
        q = q.filter(CarRequest.status == status)
    return q.all()

@router.get("/{rid}", response_model=CarRequestOut)
def get_request(rid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(CarRequest).filter(CarRequest.id == rid).first()
    if not req:
        raise HTTPException(status_code=404, detail="申请不存在")
    if not is_dispatcher(current_user) and req.applicant_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看该申请")
    return req

@router.post("", response_model=CarRequestOut)
def create_request(
    data: CarRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = CarRequest(
        request_no=gen_request_no(db),
        applicant_id=current_user.id,
        applicant_name=current_user.real_name or current_user.username,
        **data.dict()
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req

@router.put("/{rid}", response_model=CarRequestOut)
def update_request(
    rid: int,
    data: CarRequestUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = db.query(CarRequest).filter(CarRequest.id == rid).first()
    if not req:
        raise HTTPException(status_code=404, detail="申请不存在")
    if req.applicant_id != current_user.id:
        raise HTTPException(status_code=403, detail="只能修改自己的申请")
    if req.status != "pending" and req.status != "rejected":
        raise HTTPException(status_code=400, detail="只能修改待审核或已驳回的申请")
    update_data = data.dict(exclude_unset=True)
    for k, v in update_data.items():
        setattr(req, k, v)
    if req.status == "rejected":
        req.status = "pending"
        req.reject_reason = None
        req.reviewed_by = None
        req.reviewed_at = None
    db.commit()
    db.refresh(req)
    return req

@router.delete("/{rid}")
def delete_request(
    rid: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = db.query(CarRequest).filter(CarRequest.id == rid).first()
    if not req:
        raise HTTPException(status_code=404, detail="申请不存在")
    if req.applicant_id != current_user.id:
        raise HTTPException(status_code=403, detail="只能删除自己的申请")
    if req.status == "approved":
        raise HTTPException(status_code=400, detail="已通过的申请不能删除")
    db.delete(req)
    db.commit()
    return {"message": "删除成功"}

@router.post("/{rid}/review")
def review_request(
    rid: int,
    data: CarRequestReview,
    db: Session = Depends(get_db),
    current_user = require_role("admin", "dispatcher")
):
    req = db.query(CarRequest).filter(CarRequest.id == rid).first()
    if not req:
        raise HTTPException(status_code=404, detail="申请不存在")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="只能审核待审核的申请")
    
    if data.approved:
        order = DispatchOrder(
            order_no=gen_order_no(db),
            applicant_name=req.applicant_name,
            applicant_dept=req.applicant_dept,
            destination=req.destination,
            purpose=req.purpose,
            planned_start=req.expected_time,
            status="pending"
        )
        db.add(order)
        db.flush()
        req.dispatch_order_id = order.id
        req.status = "approved"
    else:
        if not data.reject_reason:
            raise HTTPException(status_code=400, detail="驳回必须说明原因")
        req.status = "rejected"
        req.reject_reason = data.reject_reason
    
    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now()
    db.commit()
    return {"message": "审核成功"}
