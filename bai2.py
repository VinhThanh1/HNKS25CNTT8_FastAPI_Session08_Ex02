from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Literal
import re

app = FastAPI()

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


# ======================
# Models
# ======================

class Asset(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: Literal["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int = Field(ge=1, le=12)


# ======================
# CRUD Assets
# ======================

@app.post("/assets")
def create_asset(asset: Asset):

    for a in assets:
        if a["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Mã serial đã tồn tại trong hệ thống"
            )

    new_asset = asset.model_dump()
    new_asset["id"] = len(assets) + 1

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        min_stock: Optional[int] = None
):

    result = assets

    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [
            a for a in result
            if a["status"] == status
        ]

    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(
        status_code=404,
        detail="Không tìm thấy tài sản thiết bị"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, updated_asset: Asset):

    for index, asset in enumerate(assets):

        if asset["id"] == asset_id:

            for a in assets:
                if (
                    a["serial_number"].lower() == updated_asset.serial_number.lower()
                    and a["id"] != asset_id
                ):
                    raise HTTPException(
                        status_code=400,
                        detail="Mã serial đã tồn tại trong hệ thống"
                    )

            assets[index] = {
                "id": asset_id,
                **updated_asset.model_dump()
            }

            return assets[index]

    raise HTTPException(
        status_code=404,
        detail="Không tìm thấy tài sản thiết bị"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for index, asset in enumerate(assets):
        if asset["id"] == asset_id:
            deleted_asset = assets.pop(index)
            return deleted_asset

    raise HTTPException(
        status_code=404,
        detail="Không tìm thấy tài sản thiết bị"
    )


# ======================
# Allocation APIs
# ======================

@app.post("/allocations")
def create_allocation(allocation: Allocation):

    asset = None

    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy tài sản thiết bị"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Thiết bị hiện không sẵn sàng để cấp phát"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Số lượng yêu cầu cấp phát vượt quá số lượng tồn kho"
        )

    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    if not re.match(email_pattern, allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Địa chỉ email không đúng định dạng"
        )

    new_allocation = allocation.model_dump()
    new_allocation["id"] = len(allocations) + 1

    allocations.append(new_allocation)

    # cập nhật tồn kho sau khi cấp phát
    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations