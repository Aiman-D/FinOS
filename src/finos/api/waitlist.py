from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from finos.db.engine import get_session
from finos.db.models import WaitlistLead

router = APIRouter(prefix="/waitlist", tags=["waitlist"])

class WaitlistRequest(BaseModel):
    email: EmailStr

@router.post("/join")
async def join_waitlist(req: WaitlistRequest, session: Session = Depends(get_session)):
    """Add a user's email to the launch waitlist."""
    try:
        new_lead = WaitlistLead(email=req.email)
        session.add(new_lead)
        session.commit()
        return {"status": "success", "message": "Joined waitlist!"}
    except IntegrityError:
        session.rollback()
        # Already exists, we can just return success anyway so we don't leak info, or a specific msg
        return {"status": "success", "message": "Already on the waitlist!"}
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
