"""
Database models
"""
from app.models.base import Base

# Import User model first
from app.models.user import User
from app.models.invitations import UserInvitation

# Import all models to ensure they are registered
from app.models.inventory import (
    Supplier,
    Category,
    Component,
    PurchaseRequisition,
    PurchaseOrder,
    ReplenishTransaction,
    ConsumptionTransaction,
)

from app.models.sales import (
    Customer,
    Product,
    RFQ,
    RFQItem,
    Quotation,
    QuotationItem,
    SalesOrder,
    SalesOrderItem,
)

from app.models.manufacturing import (
    ManufacturingOrder,
    MaterialRequisition,
    MaterialRequisitionItem,
    BillOfMaterial,
    BOMItem,
    WorkCenter,
    OperationRoute,
    RouteOperation,
    ManufacturingOrderOperation,
    WorkCenterSchedule,
)

from app.models.notifications import (
    Notification,
)

from app.models.quality import (
    InspectionPoint,
    InspectionResult,
    Defect,
    NonConformanceReport,
    ReworkOperation,
    CorrectiveAction,
    QualityHold,
)

from app.models.permissions import (
    Permission,
    Role,
)

from app.models.procurement import (
    SupplierPerformance,
    ProcurementRFQ,
    SupplierQuote,
    SupplierContract,
    ContractPricing,
    ComponentInventoryPolicy,
    DemandForecast,
    ComponentPriceHistory,
    ProcurementBudget,
)
from app.models.enterprise import (
    Attachment,
    ApprovalInstance,
    ApprovalPolicy,
    AuditEvent,
    CostCenter,
    Currency,
    ExchangeRate,
    IdempotencyRecord,
    Item,
    ItemRevision,
    Organization,
    OutboxMessage,
    Party,
    Site,
    UnitOfMeasure,
    Warehouse,
    WarehouseBin,
)
from app.models.finance import (
    CostVariance,
    FiscalPeriod,
    Journal,
    JournalEntry,
    LedgerAccount,
    StockMovement,
)


__all__ = [
    "Base",
    "User",
    "UserInvitation",
    # Inventory
    "Supplier",
    "Category",
    "Component",
    "PurchaseRequisition",
    "PurchaseOrder",
    "ReplenishTransaction",
    "ConsumptionTransaction",
    # Sales
    "Customer",
    "Product",
    "RFQ",
    "RFQItem",
    "Quotation",
    "QuotationItem",
    "SalesOrder",
    "SalesOrderItem",
    # Manufacturing
    "ManufacturingOrder",
    "MaterialRequisition",
    "MaterialRequisitionItem",
    "BillOfMaterial",
    "BOMItem",
    "WorkCenter",
    "OperationRoute",
    "RouteOperation",
    "ManufacturingOrderOperation",
    "WorkCenterSchedule",
    # Notifications
    "Notification",
    # Quality Management
    "InspectionPoint",
    "InspectionResult",
    "Defect",
    "NonConformanceReport",
    "ReworkOperation",
    "CorrectiveAction",
    "QualityHold",
    # Permissions
    "Permission",
    "Role",
    # Procurement
    "SupplierPerformance",
    "ProcurementRFQ",
    "SupplierQuote",
    "SupplierContract",
    "ContractPricing",
    "ComponentInventoryPolicy",
    "DemandForecast",
    "ComponentPriceHistory",
    "ProcurementBudget",
    # Enterprise platform
    "Organization", "Site", "Warehouse", "WarehouseBin", "CostCenter",
    "Party", "UnitOfMeasure", "Item", "ItemRevision", "Currency",
    "ExchangeRate", "ApprovalPolicy", "ApprovalInstance", "AuditEvent",
    "OutboxMessage", "IdempotencyRecord", "Attachment",
    # Finance and immutable ledgers
    "FiscalPeriod", "LedgerAccount", "Journal", "JournalEntry",
    "StockMovement", "CostVariance",
]


