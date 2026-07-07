from fastapi import FastAPI, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

import models
from database import engine, get_db
from schemas import ParkingSlotCreate, ParkingSlotResponseData, StandardResponse

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Technology Parking Lot Management API")

@app.post("/parking-slots", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def create_parking_slot(request: Request, slot_in: ParkingSlotCreate, db: Session = Depends(get_db)):
    db_slot = models.ParkingSlot(
        slot_code=slot_in.slot_code,
        zone_name=slot_in.zone_name,
        max_weight=slot_in.max_weight
    )
    
    try:
        db.add(db_slot)
        db.commit()
        db.refresh(db_slot)
        
        # Chuyển đổi dữ liệu ORM sang dict/pydantic để trả về
        data_res = ParkingSlotResponseData.from_orm(db_slot)
        
        return StandardResponse(
            statusCode=201,
            message="Thêm vị trí đỗ xe thành công",
            error=None,
            data=data_res,
            path=str(request.url.path)
        )
        
    except IntegrityError as e:
        db.rollback()  # Hoàn tác dữ liệu nếu xảy ra lỗi xung đột (ví dụ: trùng unique slot_code)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mã vị trí đỗ xe '{slot_in.slot_code}' đã tồn tại hoặc dữ liệu không hợp lệ."
        )
    except Exception as e:
        db.rollback()  # Hoàn tác hệ thống khi gặp bất kỳ lỗi nghẽn mạch/DB nào khác
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Hệ thống xảy ra sự cố, vui lòng thử lại sau."
        )

# 2. API: Lấy danh sách toàn bộ vị trí đỗ xe (GET)
@app.get("/parking-slots", response_model=StandardResponse)
def get_all_parking_slots(request: Request, db: Session = Depends(get_db)):
    slots = db.query(models.ParkingSlot).all()
    data_res = [ParkingSlotResponseData.from_orm(slot) for slot in slots]
    
    return StandardResponse(
        statusCode=200,
        message="Lấy danh sách vị trí đỗ xe thành công",
        error=None,
        data=data_res,
        path=str(request.url.path)
    )

# 3. API: Lấy thông tin chi tiết một vị trí đỗ xe (GET)
@app.get("/parking-slots/{slot_id}", response_model=StandardResponse)
def get_parking_slot_detail(slot_id: int, request: Request, db: Session = Depends(get_db)):
    slot = db.query(models.ParkingSlot).filter(models.ParkingSlot.id == slot_id).first()
    
    if not slot:
        # Trả về lỗi 404 đúng định dạng cấu trúc chuẩn hóa nếu không tìm thấy ID
        return StandardResponse(
            statusCode=404,
            message="Parking slot not found",
            error="Not Found",
            data=None,
            path=str(request.url.path)
        )
        
    data_res = ParkingSlotResponseData.from_orm(slot)
    return StandardResponse(
        statusCode=200,
        message="Lấy thông tin chi tiết vị trí đỗ xe thành công",
        error=None,
        data=data_res,
        path=str(request.url.path)
    )