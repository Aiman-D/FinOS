import os

import stripe
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/billing", tags=["billing"])

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "sk_test_mock")

class CheckoutRequest(BaseModel):
    user_id: str
    tier: str

@router.post("/checkout/create-session")
async def create_checkout_session(req: CheckoutRequest):
    """Create a Stripe checkout session for FinOS Pro."""
    try:
        # In a real app, you'd look up the Stripe Customer ID from the DB
        # Here we mock it for the portfolio demonstration
        
        # If no real stripe key, return a mock URL
        if stripe.api_key == "sk_test_mock" or not stripe.api_key.startswith("sk_"):
            return {"url": "https://stripe.com/checkout/mock-session"}
            
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[
                {
                    'price_data': {
                        'currency': 'inr',
                        'product_data': {
                            'name': 'FinOS Pro Subscription',
                        },
                        'unit_amount': 200000, # ₹2000.00
                        'recurring': {
                            'interval': 'month',
                        }
                    },
                    'quantity': 1,
                },
            ],
            mode='subscription',
            success_url='http://localhost:5173/dashboard?session_id={CHECKOUT_SESSION_ID}',
            cancel_url='http://localhost:5173/pricing',
            client_reference_id=req.user_id,
        )
        return {"url": checkout_session.url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
