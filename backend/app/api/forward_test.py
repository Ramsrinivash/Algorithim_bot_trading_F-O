from fastapi import APIRouter, Depends
from app.api.dashboard import require_auth
from app.strategy.forward_test import ForwardTestTracker

router = APIRouter(prefix="/api/v1/forward-test", dependencies=[Depends(require_auth)])
tracker = ForwardTestTracker()


@router.get("/summary")
def get_forward_test_summary() -> dict:
    return tracker.get_summary()
