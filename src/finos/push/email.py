"""AWS SES Email Integration."""

import os
import boto3
from datetime import datetime, timezone
from finos.push.whatsapp import log_push

SES_REGION = os.getenv("SES_REGION", "ap-south-1")
SES_FROM_EMAIL = os.getenv("SES_FROM_EMAIL", "hello@finos.ai")

def generate_digest_html(user_name: str, net_worth_delta: str, insights: list[str], action_items: list[str]) -> str:
    """Generate the HTML template for the weekly Sunday digest."""
    insights_html = "".join([f"<li>{i}</li>" for i in insights])
    actions_html = "".join([f"<li><strong>{a}</strong></li>" for a in action_items])
    
    return f"""
    <html>
    <head>
    <style>
        body {{ font-family: 'Inter', sans-serif; color: #1a1a1a; line-height: 1.6; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #0a0a0a; color: #ffffff; padding: 20px; text-align: center; border-radius: 8px 8px 0 0; }}
        .content {{ padding: 20px; border: 1px solid #e5e5e5; border-top: none; border-radius: 0 0 8px 8px; }}
        .stat {{ font-size: 24px; font-weight: bold; color: #22c55e; }}
        .section-title {{ color: #0a0a0a; margin-top: 24px; border-bottom: 2px solid #e5e5e5; padding-bottom: 8px; }}
    </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>FinOS Weekly Digest</h2>
            </div>
            <div class="content">
                <p>Hi {user_name},</p>
                <p>Here is your financial summary for the week.</p>
                
                <h3 class="section-title">Net Worth Update</h3>
                <p>Your net worth changed by <span class="stat">{net_worth_delta}</span> this week.</p>
                
                <h3 class="section-title">Top 3 Insights</h3>
                <ul>
                    {insights_html}
                </ul>
                
                <h3 class="section-title">Action Items</h3>
                <ul>
                    {actions_html}
                </ul>
                
                <p style="margin-top: 30px; font-size: 12px; color: #888;">
                    This is an autonomously generated email from your FinOS co-pilot.
                </p>
            </div>
        </div>
    </body>
    </html>
    """

def send_weekly_digest(user_id: str, to_email: str, user_name: str, net_worth_delta: str, insights: list[str], action_items: list[str]) -> bool:
    """Send the weekly digest via AWS SES."""
    html_body = generate_digest_html(user_name, net_worth_delta, insights, action_items)
    subject = "Your FinOS Weekly Digest"
    
    try:
        # Check if we should actually call boto3
        if os.getenv("AWS_ACCESS_KEY_ID"):
            client = boto3.client('ses', region_name=SES_REGION)
            response = client.send_email(
                Destination={'ToAddresses': [to_email]},
                Message={
                    'Body': {
                        'Html': {'Charset': "UTF-8", 'Data': html_body},
                        'Text': {'Charset': "UTF-8", 'Data': "Please view this email in an HTML compatible client."}
                    },
                    'Subject': {'Charset': "UTF-8", 'Data': subject},
                },
                Source=SES_FROM_EMAIL
            )
            print(f"Email sent! Message ID: {response['MessageId']}")
        else:
            print(f"[MOCK EMAIL to {to_email}] Subject: {subject}")
            
        log_push(user_id, "email", "supervisor", "Weekly Digest Sent")
        return True
    except Exception as exc:
        print(f"SES Error: {exc}")
        return False
