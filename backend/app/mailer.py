import logging
from html import escape

import httpx

from .config import get_settings

logger = logging.getLogger(__name__)


def money(pence: int) -> str:
    return f"£{pence // 100:,}.{pence % 100:02d}"


def send_email(to: str, subject: str, html_body: str, text_body: str = "") -> None:
    """Send one email through Resend. Problems are logged and never crash the request that triggered it."""
    settings = get_settings()
    if not settings.resend_api_key:
        # Development without a key: show the email in the server log so links can be copied from it.
        logger.warning("Email not sent (RESEND_API_KEY is not set). To: %s | Subject: %s\n%s", to, subject, text_body)
        return
    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={"from": settings.email_from, "to": [to], "subject": subject, "html": html_body, "text": text_body},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        logger.exception("Could not send email '%s' to %s", subject, to)


def password_reset_email(full_name: str, link: str, minutes: int):
    subject = "Reset your password"
    text = (
        f"Hello {full_name},\n\nUse this link to choose a new password (it works once and expires in "
        f"{minutes} minutes):\n{link}\n\nIf you did not ask for this, you can ignore this email.\n"
    )
    html = (
        f"<p>Hello {escape(full_name)},</p>"
        f"<p>Use the button below to choose a new password. The link works once and expires in {minutes} minutes.</p>"
        f'<p><a href="{escape(link)}" style="background:#b45309;color:#fff;padding:10px 16px;'
        f'border-radius:6px;text-decoration:none;">Choose a new password</a></p>'
        f"<p>If you did not ask for this, you can ignore this email.</p>"
    )
    return subject, html, text


def order_confirmation_email(order, full_name: str):
    subject = f"Order #{order.id} confirmed, thank you"
    lines = [f"{item.product_name} x {item.quantity}: {money(item.unit_price_pence * item.quantity)}" for item in order.items]
    address = ", ".join(part for part in [order.address_line1, order.address_line2, order.city, order.postcode, order.country] if part)
    text = (
        f"Hello {full_name},\n\nThank you. We have received your payment for order #{order.id}.\n\n"
        + "\n".join(lines)
        + f"\n\nTotal: {money(order.total_pence)}\nDelivering to: {order.full_name}, {address}\n"
    )
    rows = "".join(
        f"<tr><td>{escape(item.product_name)} x {item.quantity}</td>"
        f'<td style="text-align:right;">{money(item.unit_price_pence * item.quantity)}</td></tr>'
        for item in order.items
    )
    html = (
        f"<p>Hello {escape(full_name)},</p>"
        f"<p>Thank you. We have received your payment for <strong>order #{order.id}</strong>.</p>"
        f'<table style="border-collapse:collapse;min-width:300px;">{rows}'
        f'<tr><td style="border-top:1px solid #ccc;"><strong>Total</strong></td>'
        f'<td style="border-top:1px solid #ccc;text-align:right;"><strong>{money(order.total_pence)}</strong></td></tr></table>'
        f"<p>Delivering to: {escape(order.full_name)}, {escape(address)}</p>"
    )
    return subject, html, text
