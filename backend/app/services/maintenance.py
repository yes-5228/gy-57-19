from datetime import datetime

from fastapi import HTTPException, status

from app.models import CarMaintenance, MaintenanceStatus
from app.schemas import (
    CancelledAppointmentInfo,
    CarMaintenanceCreate,
    CarMaintenanceRead,
    CarMaintenanceReadWithCancellations,
)
from app.store import appointments, car_maintenances, coaches, next_id, AppointmentStatus, students


def maintenance_to_read(maintenance: CarMaintenance) -> CarMaintenanceRead:
    coach = coaches[maintenance.coach_id]
    return CarMaintenanceRead(
        id=maintenance.id,
        coach_id=coach.id,
        coach_name=coach.name,
        car_no=coach.car_no,
        start_time=maintenance.start_time,
        end_time=maintenance.end_time,
        status=maintenance.status,
        reason=maintenance.reason,
        created_at=maintenance.created_at,
    )


def _maintenance_with_cancellations(
    maintenance: CarMaintenance,
    cancelled: list[CancelledAppointmentInfo],
) -> CarMaintenanceReadWithCancellations:
    base = maintenance_to_read(maintenance)
    return CarMaintenanceReadWithCancellations(
        **base.model_dump(),
        cancelled_appointments=cancelled,
    )


def list_maintenances(
    coach_id: int | None = None,
    status_filter: MaintenanceStatus | None = None,
) -> list[CarMaintenanceRead]:
    values = sorted(car_maintenances.values(), key=lambda item: item.start_time)
    if coach_id is not None:
        values = [item for item in values if item.coach_id == coach_id]
    if status_filter is not None:
        values = [item for item in values if item.status == status_filter]
    return [maintenance_to_read(item) for item in values]


def _as_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone().replace(tzinfo=None)


def _find_conflict_appointments(coach_id: int, start_time: datetime, end_time: datetime):
    return [
        item
        for item in appointments.values()
        if item.status == AppointmentStatus.booked
        and item.coach_id == coach_id
        and start_time < item.end_time
        and end_time > item.start_time
    ]


def _cancel_conflicts(conflicts) -> list[CancelledAppointmentInfo]:
    cancelled_info: list[CancelledAppointmentInfo] = []
    reason = "车辆进入维护时段，系统自动取消"
    for appt in conflicts:
        appt.status = AppointmentStatus.cancelled
        appt.cancelled_at = datetime.now()
        appt.cancel_reason = reason
        appointments[appt.id] = appt
        student = students.get(appt.student_id)
        cancelled_info.append(
            CancelledAppointmentInfo(
                appointment_id=appt.id,
                student_id=appt.student_id,
                student_name=student.name if student else "",
                start_time=appt.start_time,
                end_time=appt.end_time,
            )
        )
    return cancelled_info


def _check_maintenance_conflict(coach_id: int, start_time: datetime, end_time: datetime, exclude_maintenance_id: int | None = None) -> bool:
    return any(
        item.id != exclude_maintenance_id
        and item.status in (MaintenanceStatus.scheduled, MaintenanceStatus.in_progress)
        and item.coach_id == coach_id
        and start_time < item.end_time
        and end_time > item.start_time
        for item in car_maintenances.values()
    )


def _conflicts_to_info(conflicts) -> list[CancelledAppointmentInfo]:
    result: list[CancelledAppointmentInfo] = []
    for appt in conflicts:
        student = students.get(appt.student_id)
        result.append(
            CancelledAppointmentInfo(
                appointment_id=appt.id,
                student_id=appt.student_id,
                student_name=student.name if student else "",
                start_time=appt.start_time,
                end_time=appt.end_time,
            )
        )
    return result


def create_maintenance(payload: CarMaintenanceCreate, dry_run: bool = False) -> CarMaintenanceReadWithCancellations:
    if payload.coach_id not in coaches:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Coach not found")
    start_time = _as_naive(payload.start_time)
    end_time = _as_naive(payload.end_time)

    if end_time <= start_time:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "End time must be after start time")

    if _check_maintenance_conflict(payload.coach_id, start_time, end_time):
        raise HTTPException(status.HTTP_409_CONFLICT, "A maintenance record already exists during this time slot for this coach")

    conflicts = _find_conflict_appointments(payload.coach_id, start_time, end_time)
    conflict_info = _conflicts_to_info(conflicts)

    if dry_run:
        preview = CarMaintenance(
            id=0,
            coach_id=payload.coach_id,
            start_time=start_time,
            end_time=end_time,
            status=MaintenanceStatus.scheduled,
            reason=payload.reason,
            created_at=datetime.now(),
        )
        return _maintenance_with_cancellations(preview, conflict_info)

    cancelled = _cancel_conflicts(conflicts)

    maintenance = CarMaintenance(
        id=next_id("maintenance"),
        coach_id=payload.coach_id,
        start_time=start_time,
        end_time=end_time,
        status=MaintenanceStatus.scheduled,
        reason=payload.reason,
        created_at=datetime.now(),
    )
    car_maintenances[maintenance.id] = maintenance
    return _maintenance_with_cancellations(maintenance, cancelled)


def update_maintenance_status(maintenance_id: int, status_value: MaintenanceStatus) -> CarMaintenanceReadWithCancellations:
    maintenance = car_maintenances.get(maintenance_id)
    if not maintenance:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Maintenance record not found")

    cancelled: list[CancelledAppointmentInfo] = []
    old_status = maintenance.status
    was_active = old_status in (MaintenanceStatus.scheduled, MaintenanceStatus.in_progress)
    is_active = status_value in (MaintenanceStatus.scheduled, MaintenanceStatus.in_progress)

    maintenance.status = status_value
    car_maintenances[maintenance.id] = maintenance

    if is_active and not was_active:
        conflicts = _find_conflict_appointments(
            maintenance.coach_id,
            maintenance.start_time,
            maintenance.end_time,
        )
        cancelled = _cancel_conflicts(conflicts)

    return _maintenance_with_cancellations(maintenance, cancelled)


def delete_maintenance(maintenance_id: int) -> None:
    if maintenance_id not in car_maintenances:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Maintenance record not found")
    maintenance = car_maintenances[maintenance_id]
    if maintenance.status == MaintenanceStatus.in_progress:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot delete a maintenance record that is in progress")
    del car_maintenances[maintenance_id]
