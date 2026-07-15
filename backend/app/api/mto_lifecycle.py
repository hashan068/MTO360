"""Cross-module, permission-aware MTO lifecycle projection."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.database import get_db
from app.middleware.auth import get_current_user_id
from app.middleware.permission_checker import get_user_permissions, require_permission_prefixes
from app.models.manufacturing import (
    ManufacturingOrder,
    ManufacturingOrderOperation,
    MaterialRequisition,
)
from app.models.quality import Defect, NonConformanceReport, QualityHold
from app.models.sales import Quotation, SalesOrder, SalesOrderItem


router = APIRouter(
    prefix="/api/mto",
    tags=["MTO lifecycle"],
    dependencies=[Depends(require_permission_prefixes("sales.", "mfg.", "production.", "qa."))],
)


class LifecycleEntity(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str
    id: int
    reference: str


class LifecycleStage(BaseModel):
    key: str
    label: str
    status: str
    state: Literal["complete", "current", "blocked", "upcoming"]
    timestamp: datetime | None = None
    owner: str | None = None
    entities: list[LifecycleEntity] = Field(default_factory=list)
    summary: str | None = None


class LifecycleException(BaseModel):
    kind: Literal["blocker", "material", "quality", "schedule"]
    severity: Literal["info", "warning", "critical"]
    message: str
    entity: LifecycleEntity | None = None


class LifecycleAction(BaseModel):
    key: str
    label: str
    permission: str
    entity: LifecycleEntity


class SalesOrderLifecycle(BaseModel):
    sales_order_id: int
    customer: str
    due_date: datetime | None
    overall_status: str
    stages: list[LifecycleStage]
    blockers: list[LifecycleException]
    exceptions: list[LifecycleException]
    next_actions: list[LifecycleAction]


def _value(value: Any) -> str:
    return str(getattr(value, "value", value))


def _entity(entity_type: str, entity_id: int, prefix: str) -> LifecycleEntity:
    return LifecycleEntity(type=entity_type, id=entity_id, reference=f"{prefix}-{entity_id:05d}")


def _has_permission(permissions: set[str], permission: str) -> bool:
    return "*" in permissions or permission in permissions


def _stage_state(stage_status: str, *, has_entity: bool = True, blocked: bool = False) -> str:
    if blocked:
        return "blocked"
    if not has_entity:
        return "upcoming"
    if stage_status in {"completed", "delivered", "accepted", "pass", "passed", "closed"}:
        return "complete"
    return "current"


@router.get("/sales-orders/{sales_order_id}/lifecycle", response_model=SalesOrderLifecycle)
async def get_sales_order_lifecycle(
    sales_order_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SalesOrderLifecycle:
    """Return the traceable MTO chain and only actions the caller may perform."""

    result = await db.execute(
        select(SalesOrder)
        .where(SalesOrder.id == sales_order_id)
        .options(
            selectinload(SalesOrder.customer),
            selectinload(SalesOrder.quotation).selectinload(Quotation.rfq),
            selectinload(SalesOrder.order_items)
            .selectinload(SalesOrderItem.manufacturing_orders)
            .selectinload(ManufacturingOrder.operations)
            .selectinload(ManufacturingOrderOperation.assigned_operator),
            selectinload(SalesOrder.order_items)
            .selectinload(SalesOrderItem.manufacturing_orders)
            .selectinload(ManufacturingOrder.material_requisitions),
        )
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found")

    manufacturing_orders = [
        mo for item in order.order_items for mo in item.manufacturing_orders
    ]
    mo_ids = [mo.id for mo in manufacturing_orders]

    defects_result = await db.execute(
        select(Defect).where(
            or_(
                Defect.sales_order_id == order.id,
                Defect.manufacturing_order_id.in_(mo_ids) if mo_ids else False,
            )
        )
    )
    defects = list(defects_result.scalars().all())
    holds_result = await db.execute(
        select(QualityHold).where(
            or_(
                QualityHold.sales_order_id == order.id,
                QualityHold.manufacturing_order_id.in_(mo_ids) if mo_ids else False,
            )
        )
    )
    holds = list(holds_result.scalars().all())
    ncrs: list[NonConformanceReport] = []
    if mo_ids:
        ncr_result = await db.execute(
            select(NonConformanceReport).where(NonConformanceReport.manufacturing_order_id.in_(mo_ids))
        )
        ncrs = list(ncr_result.scalars().all())

    active_holds = [hold for hold in holds if _value(hold.status) == "active"]
    open_defects = [defect for defect in defects if _value(defect.status) not in {"closed", "resolved"}]
    open_ncrs = [ncr for ncr in ncrs if _value(ncr.status) not in {"closed", "verified"}]
    operations = [operation for mo in manufacturing_orders for operation in mo.operations]
    blocked_operations = [
        operation for operation in operations
        if _value(operation.status) == "blocked" or operation.quality_hold
    ]
    pending_materials = [
        requisition
        for mo in manufacturing_orders
        for requisition in mo.material_requisitions
        if _value(requisition.status) not in {"fulfilled", "approved"}
    ]

    blockers: list[LifecycleException] = []
    for operation in blocked_operations:
        blockers.append(
            LifecycleException(
                kind="quality" if operation.quality_hold else "blocker",
                severity="critical",
                message=operation.blocking_reason or f"{operation.name} is blocked",
                entity=_entity("operation", operation.id, "OP"),
            )
        )
    for hold in active_holds:
        blockers.append(
            LifecycleException(
                kind="quality",
                severity="critical",
                message=hold.reason,
                entity=_entity("quality_hold", hold.id, "QH"),
            )
        )
    for requisition in pending_materials:
        blockers.append(
            LifecycleException(
                kind="material",
                severity="warning",
                message=f"Material requisition {_value(requisition.status).replace('_', ' ')}",
                entity=_entity("material_requisition", requisition.id, "MR"),
            )
        )

    exceptions = list(blockers)
    for defect in open_defects:
        exceptions.append(
            LifecycleException(
                kind="quality",
                severity="critical" if _value(defect.severity) == "critical" else "warning",
                message=f"{defect.defect_number}: {defect.description}",
                entity=_entity("defect", defect.id, "DEF"),
            )
        )
    for ncr in open_ncrs:
        exceptions.append(
            LifecycleException(
                kind="quality",
                severity="warning",
                message=f"{ncr.ncr_number}: {ncr.description}",
                entity=_entity("ncr", ncr.id, "NCR"),
            )
        )

    quotation = order.quotation
    rfq = quotation.rfq if quotation else None
    mo_status = (
        "completed"
        if manufacturing_orders and all(_value(mo.status) == "completed" for mo in manufacturing_orders)
        else "blocked"
        if any(_value(mo.status) == "blocked" for mo in manufacturing_orders)
        else "in_production"
        if manufacturing_orders
        else "not_started"
    )
    operation_status = (
        "completed"
        if operations and all(_value(operation.status) == "completed" for operation in operations)
        else "blocked"
        if blocked_operations
        else "in_progress"
        if operations
        else "not_started"
    )
    quality_status = "blocked" if active_holds else "exceptions" if open_defects or open_ncrs else "clear"

    stages = [
        LifecycleStage(
            key="rfq",
            label="Request for quotation",
            status=_value(rfq.status) if rfq else "not_linked",
            state=_stage_state(_value(rfq.status), has_entity=rfq is not None) if rfq else "upcoming",
            timestamp=rfq.created_at if rfq else None,
            entities=[_entity("rfq", rfq.id, "RFQ")] if rfq else [],
        ),
        LifecycleStage(
            key="quotation",
            label="Quotation",
            status=_value(quotation.status) if quotation else "not_linked",
            state=_stage_state(_value(quotation.status), has_entity=quotation is not None) if quotation else "upcoming",
            timestamp=quotation.created_at if quotation else None,
            entities=[_entity("quotation", quotation.id, "QUO")] if quotation else [],
        ),
        LifecycleStage(
            key="sales_order",
            label="Sales order",
            status=_value(order.status),
            state=_stage_state(_value(order.status), blocked=bool(blockers)),
            timestamp=order.created_at,
            entities=[_entity("sales_order", order.id, "SO")],
        ),
        LifecycleStage(
            key="manufacturing",
            label="Manufacturing orders",
            status=mo_status,
            state=_stage_state(mo_status, has_entity=bool(manufacturing_orders), blocked=mo_status == "blocked"),
            timestamp=min((mo.created_at for mo in manufacturing_orders), default=None),
            entities=[_entity("manufacturing_order", mo.id, "MO") for mo in manufacturing_orders],
            summary=f"{len(manufacturing_orders)} order(s)",
        ),
        LifecycleStage(
            key="operations",
            label="Operations",
            status=operation_status,
            state=_stage_state(operation_status, has_entity=bool(operations), blocked=bool(blocked_operations)),
            timestamp=min((operation.actual_start or operation.scheduled_start for operation in operations if operation.actual_start or operation.scheduled_start), default=None),
            owner=next((operation.assigned_operator.username for operation in operations if operation.assigned_operator), None),
            entities=[_entity("operation", operation.id, "OP") for operation in operations],
            summary=f"{sum(_value(operation.status) == 'completed' for operation in operations)}/{len(operations)} complete",
        ),
        LifecycleStage(
            key="quality",
            label="Quality",
            status=quality_status,
            state="blocked" if active_holds else "current" if open_defects or open_ncrs else "complete" if manufacturing_orders else "upcoming",
            entities=[
                *[_entity("quality_hold", hold.id, "QH") for hold in holds],
                *[_entity("defect", defect.id, "DEF") for defect in defects],
                *[_entity("ncr", ncr.id, "NCR") for ncr in ncrs],
            ],
            summary=f"{len(open_defects)} open defect(s), {len(active_holds)} active hold(s)",
        ),
        LifecycleStage(
            key="completion",
            label="Completion",
            status="delivered" if _value(order.status) == "delivered" else "pending",
            state="complete" if _value(order.status) == "delivered" else "upcoming",
            timestamp=order.updated_at if _value(order.status) == "delivered" else None,
            entities=[_entity("sales_order", order.id, "SO")],
        ),
    ]

    permissions = await get_user_permissions(user_id, db)
    candidate_actions: list[LifecycleAction] = []
    order_entity = _entity("sales_order", order.id, "SO")
    if _value(order.status) == "pending":
        candidate_actions.append(LifecycleAction(key="confirm_order", label="Confirm order", permission="sales.orders.update", entity=order_entity))
    if _value(order.status) in {"confirmed", "processing"} and not manufacturing_orders:
        candidate_actions.append(LifecycleAction(key="release_to_production", label="Release to production", permission="mfg.orders.create", entity=order_entity))
    if manufacturing_orders and not operations:
        candidate_actions.append(LifecycleAction(key="schedule_operations", label="Schedule operations", permission="mfg.schedule.create", entity=_entity("manufacturing_order", manufacturing_orders[0].id, "MO")))
    if active_holds:
        candidate_actions.append(LifecycleAction(key="review_quality_hold", label="Review quality hold", permission="qa.holds.release", entity=_entity("quality_hold", active_holds[0].id, "QH")))
    if operations and all(_value(operation.status) == "completed" for operation in operations) and not active_holds:
        candidate_actions.append(LifecycleAction(key="complete_order", label="Mark ready to ship", permission="sales.orders.update", entity=order_entity))

    return SalesOrderLifecycle(
        sales_order_id=order.id,
        customer=order.customer.name,
        due_date=order.delivery_date,
        overall_status=_value(order.status),
        stages=stages,
        blockers=blockers,
        exceptions=exceptions,
        next_actions=[action for action in candidate_actions if _has_permission(permissions, action.permission)],
    )
