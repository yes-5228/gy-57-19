from fastapi import APIRouter, status

from app.models import MaintenanceStatus
from app.schemas import CarMaintenanceCreate, CarMaintenanceRead, CarMaintenanceReadWithCancellations, CarMaintenanceUpdateStatus
from app.services.maintenance import (
    create_maintenance,
    delete_maintenance,
    list_maintenances,
    update_maintenance_status,
)

router = APIRouter()


@router.get("", response_model=list[CarMaintenanceRead])
def get_maintenances(
    coach_id: int | None = None,
    status: MaintenanceStatus | None = None,
) -> list[CarMaintenanceRead]:
    return list_maintenances(coach_id, status)


@router.post("", response_model=CarMaintenanceReadWithCancellations, status_code=201)
def add_maintenance(payload: CarMaintenanceCreate, dry_run: bool = False) -> CarMaintenanceReadWithCancellations:
    return create_maintenance(payload, dry_run)


@router.patch("/{maintenance_id}/status", response_model=CarMaintenanceReadWithCancellations)
def set_maintenance_status(maintenance_id: int, payload: CarMaintenanceUpdateStatus) -> CarMaintenanceReadWithCancellations:
    return update_maintenance_status(maintenance_id, payload.status)


@router.delete("/{maintenance_id}", status_code=204)
def remove_maintenance(maintenance_id: int) -> None:
    delete_maintenance(maintenance_id)
