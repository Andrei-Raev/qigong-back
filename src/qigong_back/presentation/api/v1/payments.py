"""Payment endpoints.

Payment processing (Robokassa) is owned by this backend but not implemented yet,
so the create endpoint deliberately reports that payments are temporarily
unavailable instead of issuing an invoice. The integration is structured so a
Robokassa invoice-create + webhook flow can be added later.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.presentation.api.dependencies.auth import get_current_user_id

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/create", dependencies=[Depends(get_current_user_id)])
async def create_payment() -> None:
    """Start a subscription payment (temporarily unavailable)."""
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Оплата временно недоступна.",
    )
