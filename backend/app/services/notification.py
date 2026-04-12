import logging

import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import get_settings
from app.models.alert import PriceAlert
from app.models.deal import Deal

logger = logging.getLogger(__name__)

EMAIL_TEMPLATE = """\
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: #1a1a2e; color: #fff; padding: 20px; text-align: center;">
    <h1 style="margin: 0;">Big Deal</h1>
    <p style="margin: 5px 0 0; opacity: 0.8;">RPG Deal Alert</p>
  </div>
  <div style="padding: 20px; border: 1px solid #ddd; border-top: none;">
    <h2 style="color: #e94560; margin-top: 0;">{title}</h2>
    <p><strong>Store:</strong> {store}</p>
    <p>
      <span style="text-decoration: line-through; color: #999;">{original_price:.2f}&euro;</span>
      &nbsp;
      <span style="font-size: 1.3em; font-weight: bold; color: #e94560;">{deal_price:.2f}&euro;</span>
      &nbsp;
      <span style="background: #e94560; color: #fff; padding: 2px 8px; border-radius: 4px;">
        -{discount_percent}%
      </span>
    </p>
    <a href="{url}"
       style="display: inline-block; background: #e94560; color: #fff;
              padding: 12px 24px; text-decoration: none; border-radius: 4px;
              margin-top: 10px;">
      View Deal
    </a>
  </div>
  <div style="padding: 10px 20px; font-size: 0.8em; color: #999; text-align: center;">
    <p>You received this because you set up an alert for &ldquo;{alert_title}&rdquo; on Big Deal.</p>
  </div>
</body>
</html>
"""


class NotificationService:
    def __init__(self):
        self.settings = get_settings()

    async def send_deal_alert(
        self, email: str, deal: Deal, alert: PriceAlert
    ) -> None:
        html = EMAIL_TEMPLATE.format(
            title=deal.title,
            store=deal.store,
            original_price=float(deal.original_price),
            deal_price=float(deal.deal_price),
            discount_percent=deal.discount_percent,
            url=deal.url,
            alert_title=alert.game_title,
        )

        message = MIMEMultipart("alternative")
        message["From"] = self.settings.SMTP_FROM
        message["To"] = email
        message["Subject"] = f"Deal Alert: {deal.title} (-{deal.discount_percent}%)"
        message.attach(MIMEText(html, "html"))

        try:
            await aiosmtplib.send(
                message,
                hostname=self.settings.SMTP_HOST,
                port=self.settings.SMTP_PORT,
                username=self.settings.SMTP_USERNAME or None,
                password=self.settings.SMTP_PASSWORD or None,
                start_tls=bool(self.settings.SMTP_USERNAME),
            )
            logger.info("Sent deal alert to %s for '%s'", email, deal.title)
        except Exception:
            logger.exception("Failed to send deal alert to %s", email)
