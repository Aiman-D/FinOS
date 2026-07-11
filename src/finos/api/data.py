from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from finos.api.auth import get_current_user
from finos.db.engine import get_session
from finos.db.models import Holding

router = APIRouter(prefix="/data", tags=["data"])


class HoldingCreate(BaseModel):
    ticker: str
    exchange: str = "NSE"
    quantity: float
    avg_cost: float
    current_price: float | None = None


@router.get("/holdings", response_model=list[Holding])
async def get_holdings(current_user: Annotated[str, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]):
    """Get all holdings for the current user."""
    statement = select(Holding).where(Holding.user_id == current_user)
    results = session.exec(statement).all()
    return results


@router.post("/holdings", response_model=Holding)
async def add_holding(
    holding_in: HoldingCreate,
    current_user: Annotated[str, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    """Add a new holding for the current user."""
    # Use current price if provided, else mock it same as avg_cost for demo
    current_price = holding_in.current_price or holding_in.avg_cost
    unrealised_pnl = (current_price - holding_in.avg_cost) * holding_in.quantity

    new_holding = Holding(
        user_id=current_user,
        ticker=holding_in.ticker.upper(),
        exchange=holding_in.exchange.upper(),
        quantity=holding_in.quantity,
        avg_cost=holding_in.avg_cost,
        current_price=current_price,
        unrealised_pnl=unrealised_pnl,
        weight_pct=0.0,  # Will be dynamically calculated later
    )

    session.add(new_holding)
    session.commit()
    session.refresh(new_holding)
    return new_holding


@router.delete("/holdings/{holding_id}")
async def delete_holding(
    holding_id: int,
    current_user: Annotated[str, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    """Delete a holding."""
    holding = session.get(Holding, holding_id)
    if not holding or holding.user_id != current_user:
        raise HTTPException(status_code=404, detail="Holding not found")

    session.delete(holding)
    session.commit()
    return {"status": "ok"}


class BulkImportRequest(BaseModel):
    csv_text: str


@router.post("/holdings/import")
async def import_holdings_csv(
    payload: BulkImportRequest,
    current_user: Annotated[str, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    """Parse CSV text and bulk-insert holdings.

    Expected columns (case-insensitive, flexible):
    ticker, exchange, quantity, avg_cost

    Also accepts common brokerage export columns like:
    symbol, stock, scrip, qty, shares, price, average_price, buy_avg
    """
    import csv
    import io

    # Strip comment lines (lines starting with #) and blank lines
    clean_lines = [line for line in payload.csv_text.strip().splitlines() if line.strip() and not line.strip().startswith("#")]
    clean_csv = "\n".join(clean_lines)

    if len(clean_lines) < 2:
        raise HTTPException(status_code=400, detail="CSV must have a header row and at least one data row")

    reader = csv.DictReader(io.StringIO(clean_csv))

    # Normalize header names
    field_map = {}
    raw_fields = reader.fieldnames or []
    lower_fields = {f.strip().lower().replace(" ", "_"): f for f in raw_fields}

    # Ticker detection
    for candidate in ["ticker", "symbol", "stock", "scrip", "instrument", "name"]:
        if candidate in lower_fields:
            field_map["ticker"] = lower_fields[candidate]
            break

    # Exchange detection
    for candidate in ["exchange", "market", "segment"]:
        if candidate in lower_fields:
            field_map["exchange"] = lower_fields[candidate]
            break

    # Quantity detection
    for candidate in ["quantity", "qty", "shares", "units", "no_of_shares"]:
        if candidate in lower_fields:
            field_map["quantity"] = lower_fields[candidate]
            break

    # Avg cost detection
    for candidate in [
        "avg_cost",
        "average_cost",
        "avg_price",
        "average_price",
        "buy_avg",
        "buy_price",
        "price",
        "cost",
    ]:
        if candidate in lower_fields:
            field_map["avg_cost"] = lower_fields[candidate]
            break

    if "ticker" not in field_map:
        raise HTTPException(status_code=400, detail=f"Could not find a ticker/symbol column. Found columns: {raw_fields}")
    if "quantity" not in field_map:
        raise HTTPException(status_code=400, detail=f"Could not find a quantity column. Found columns: {raw_fields}")
    if "avg_cost" not in field_map:
        raise HTTPException(status_code=400, detail=f"Could not find an avg_cost/price column. Found columns: {raw_fields}")

    created = 0
    errors = []

    for i, row in enumerate(reader, start=2):
        try:
            ticker_val = row[field_map["ticker"]].strip().upper()
            if not ticker_val:
                continue

            exchange_val = row.get(field_map.get("exchange", ""), "NSE").strip().upper() or "NSE"

            qty_str = row[field_map["quantity"]].strip().replace(",", "")
            cost_str = row[field_map["avg_cost"]].strip().replace(",", "").replace("₹", "").replace("$", "")

            quantity = float(qty_str)
            avg_cost = float(cost_str)

            if quantity <= 0 or avg_cost <= 0:
                errors.append(f"Row {i}: Invalid quantity or cost for {ticker_val}")
                continue

            new_holding = Holding(
                user_id=current_user,
                ticker=ticker_val,
                exchange=exchange_val,
                quantity=quantity,
                avg_cost=avg_cost,
                current_price=avg_cost,
                unrealised_pnl=0.0,
                weight_pct=0.0,
            )
            session.add(new_holding)
            created += 1
        except (ValueError, KeyError) as e:
            errors.append(f"Row {i}: {str(e)}")

    session.commit()

    return {"status": "ok", "created": created, "errors": errors}
