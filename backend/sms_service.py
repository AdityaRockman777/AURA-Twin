
import os
from twilio.rest import Client


def send_sms(message: str) -> bool:
    """
    Send an SMS using Twilio.

    Credentials and phone numbers are read from environment variables.
    Returns True if Twilio accepts the message, otherwise False.
    """

    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM_NUMBER")
    to_number = os.getenv("ALERT_PHONE_NUMBER")

    if not all([account_sid, auth_token, from_number, to_number]):
        print("SMS not configured. Missing Twilio environment variables.")
        return False

    try:
        client = Client(account_sid, auth_token)

        sms = client.messages.create(
            body=message,
            from_=from_number,
            to=to_number
        )

        print(f"SMS accepted by Twilio. SID: {sms.sid}")
        return True

    except Exception as error:
        print(f"SMS sending failed: {error}")
        return False
