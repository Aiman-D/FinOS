"""WhatsApp Push Integration via Twilio."""

import os
from datetime import datetime, timezone
import psycopg2

from twilio.rest import Client
from finos.tools.db import get_pg_connection

# In a production environment, we'd pull these from Secrets Manager
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "mock_sid")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "mock_token")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "whatsapp:+14155238886")

def log_push(user_id: str, channel: str, agent: str, message: str):
    """Log the push notification to the database (push_log table)."""
    try:
        with get_pg_connection() as conn:
            with conn.cursor() as cur:
                # We assume a push_log table exists in our DB schema
                cur.execute(
                    """
                    INSERT INTO push_log (user_id, channel, agent, message, sent_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (user_id, channel, agent, message, datetime.now(timezone.utc))
                )
            conn.commit()
    except Exception as exc:
        print(f"Failed to log push notification: {exc}")

def send_whatsapp(user_id: str, to_number: str, agent: str, message: str) -> bool:
    """Send a WhatsApp message via Twilio.
    
    Args:
        user_id: The ID of the user.
        to_number: The user's WhatsApp number (e.g. 'whatsapp:+919876543210')
        agent: The agent that triggered the alert (for logging).
        message: The message to send. Must be < 160 chars.
    """
    if len(message) > 160:
        # Enforce the 160 character limit rule
        message = message[:157] + "..."
        
    try:
        # If we have real keys, send the message
        if TWILIO_ACCOUNT_SID != "mock_sid":
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            message_instance = client.messages.create(
                body=message,
                from_=TWILIO_FROM_NUMBER,
                to=to_number
            )
            print(f"WhatsApp sent: {message_instance.sid}")
        else:
            # Mock sending
            print(f"[MOCK WHATSAPP to {to_number}] {message}")
            
        log_push(user_id, "whatsapp", agent, message)
        return True
    except Exception as exc:
        print(f"Twilio error: {exc}")
        return False
