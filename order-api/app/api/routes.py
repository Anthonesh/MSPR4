# order-api/dev/src/api/routes.py
from fastapi                        import APIRouter, Depends, HTTPException, status
from app.schemas.order_schemas  import OrderCreate, OrderOut, OrderUpdate
from app.services.order_service import OrderService
from app.core.database               import get_session
from sqlalchemy.orm                 import Session
from typing                         import List
import logging

# Sécurité (chemin cohérent avec ta structure "dev/src")
from app.security.security import require_read, require_write

logger = logging.getLogger("order-api")

def get_order_service(db: Session = Depends(get_session)):
    return OrderService(db)

router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)

# ============================================================================= CREATE =============================================================================
# Cette route nécessite un token avec le rôle en écriture
@router.post(
    "/", 
    response_model=OrderOut, 
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write)]
)
def create_order(
    order: OrderCreate,
    service: OrderService = Depends(get_order_service)
):
    logger.info(f"Creating order for customer {order.customer_id}")
    return service.create_order(order)


# ============================================================================= READ =============================================================================
# Cette route nécessite un token avec le rôle en lecture
@router.get(
    "/{order_id}", 
    response_model=OrderOut,
    dependencies=[Depends(require_read)]
)
def get_order(
    order_id: int,
    service: OrderService = Depends(get_order_service)
):
    try:
        logger.info(f"Fetching order {order_id}")
        order = service.get_order(order_id)
        if not order:
            logger.warning(f"Order {order_id} not found")
            raise HTTPException(status_code=404, detail="Order not found")
        return order
    except HTTPException:
        raise
    except Exception:
        logger.exception("Error fetching order")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================= LIST ALL =============================================================================
# Cette route nécessite un token avec le rôle en lecture
@router.get(
    "/", 
    response_model=List[OrderOut],
    dependencies=[Depends(require_read)]
)
def list_orders(
    service: OrderService = Depends(get_order_service)
):
    try:
        logger.info("Listing all orders")
        return service.list_orders()
    except Exception:
        logger.exception("Error listing orders")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================= LIST BY CUSTOMER =============================================================================
# Cette route nécessite un token avec le rôle en lecture
@router.get(
    "/customers/{customer_id}/orders", 
    response_model=List[OrderOut],
    dependencies=[Depends(require_read)]
)
def list_orders_by_customer(
    customer_id: int,
    service: OrderService = Depends(get_order_service)
):
    try:
        logger.info(f"Listing orders for customer {customer_id}")
        return service.list_orders_by_customer(customer_id)
    except Exception:
        logger.exception("Error listing orders by customer")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================= UPDATE =============================================================================
# Cette route nécessite un token avec le rôle en écriture
@router.patch(
    "/{order_id}", 
    response_model=OrderOut,
    dependencies=[Depends(require_write)]
)
def update_order(
    order_id: int,
    order_update: OrderUpdate,
    service: OrderService = Depends(get_order_service)
):
    try:
        logger.info(f"Updating order {order_id}")
        updated = service.update_order(order_id, order_update)
        if not updated:
            logger.warning(f"Order {order_id} not found for update")
            raise HTTPException(status_code=404, detail="Order not found")
        return updated
    except HTTPException:
        raise
    except Exception:
        logger.exception("Error updating order")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================= DELETE =============================================================================
# Cette route nécessite un token avec le rôle en écriture
@router.delete(
    "/{order_id}", 
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_write)]
)
def delete_order(
    order_id: int,
    service: OrderService = Depends(get_order_service)
):
    try:
        logger.info(f"Deleting order {order_id}")
        deleted = service.delete_order(order_id)
        if not deleted:
            logger.warning(f"Order {order_id} not found for deletion")
            raise HTTPException(status_code=404, detail="Order not found")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Error deleting order")
        raise HTTPException(status_code=500, detail="Internal server error")
