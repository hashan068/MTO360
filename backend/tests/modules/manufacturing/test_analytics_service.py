from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.manufacturing import WorkCenter, WorkCenterSchedule
from app.modules.manufacturing.application.services.analytics_service import (
    AnalyticsService,
)


@pytest.mark.asyncio
async def test_bottleneck_analysis_uses_active_work_center_contract(
    db_session: AsyncSession,
):
    active = WorkCenter(
        name="Assembly",
        code="ASM-01",
        capacity_hours_per_day=Decimal("8.0"),
        is_active=True,
    )
    inactive = WorkCenter(
        name="Retired station",
        code="OLD-01",
        capacity_hours_per_day=Decimal("8.0"),
        is_active=False,
    )
    db_session.add_all([active, inactive])
    await db_session.flush()
    db_session.add(
        WorkCenterSchedule(
            work_center_id=active.id,
            date=date.today(),
            available_capacity_minutes=480,
            scheduled_capacity_minutes=432,
            utilization_percentage=Decimal("90.0"),
        )
    )
    await db_session.commit()

    result = await AnalyticsService(db_session).get_bottleneck_analysis(limit=10)

    assert result == [
        {
            "work_center_id": active.id,
            "work_center_name": "Assembly",
            "avg_utilization_pct": 90.0,
            "pending_operations_count": 0,
            "avg_wait_time_hours": 0.0,
            "bottleneck_score": 36.0,
            "rank": 1,
        }
    ]


@pytest.mark.asyncio
async def test_bottleneck_endpoint_returns_a_stable_list_contract(
    client,
    auth_headers,
):
    response = await client.get(
        "/api/manufacturing/analytics/bottlenecks?limit=10",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)
