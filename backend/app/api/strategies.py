from fastapi import APIRouter, Depends, HTTPException
from app.api.dashboard import require_auth
from app.strategy.builder import StrategyConfig, StrategyRegistry

router = APIRouter(prefix="/api/v1/strategies", dependencies=[Depends(require_auth)])
registry = StrategyRegistry()


@router.get("")
def list_strategies() -> dict:
    return {"items": [s.model_dump() for s in registry.list_all()]}


@router.post("")
def create_strategy(cfg: StrategyConfig) -> dict:
    try:
        saved = registry.create(cfg)
        return saved.model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{sid}/duplicate")
def duplicate_strategy(sid: str) -> dict:
    try:
        return registry.duplicate(sid).model_dump()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Strategy not found") from exc


@router.post("/{sid}/toggle")
def toggle_strategy(sid: str, enabled: bool) -> dict:
    try:
        return registry.toggle(sid, enabled).model_dump()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Strategy not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{sid}")
def update_strategy(sid: str, cfg: StrategyConfig) -> dict:
    if sid not in registry._store:
        raise HTTPException(status_code=404, detail="Strategy not found")
    try:
        registry.validate_before_activation(cfg)
        updated = cfg.model_copy(update={"id": sid})
        registry._store[sid] = updated
        return updated.model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{sid}")
def delete_strategy(sid: str) -> dict:
    if sid not in registry._store:
        raise HTTPException(status_code=404, detail="Strategy not found")
    registry._store.pop(sid)
    return {"deleted": True}


@router.post("/{sid}/validate")
def validate_strategy(sid: str) -> dict:
    if sid not in registry._store:
        raise HTTPException(status_code=404, detail="Strategy not found")
    try:
        registry.validate_before_activation(registry._store[sid])
        return {"valid": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{sid}/signals")
def get_strategy_signals(sid: str) -> dict:
    if sid not in registry._store:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return {"strategy_id": sid, "signals": []}
