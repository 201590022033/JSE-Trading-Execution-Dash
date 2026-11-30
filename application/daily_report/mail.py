"""Gmail-compatible report delivery. Never include SMTP responses in errors."""
from dataclasses import dataclass, field
from email.message import EmailMessage
import smtplib
import ssl
import time


class DeliveryError(Exception):
    """A safe, non-secret diagnostic suitable for the local interface."""


@dataclass(frozen=True)
class MailConfig:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    sender: str = field(repr=False)
    recipient: str = field(repr=False)

    @classmethod
    def from_mapping(cls, values):
        try:
            config = cls(values.get('JSE_REPORT_SMTP_HOST', 'smtp.gmail.com'),
                         int(values.get('JSE_REPORT_SMTP_PORT', '465')),
                         values['JSE_REPORT_SMTP_USER'], values['JSE_REPORT_SMTP_PASSWORD'],
                         values['JSE_REPORT_FROM'], values['JSE_REPORT_TO'])
        except (KeyError, ValueError, TypeError):
            raise DeliveryError('Mail configuration is incomplete or invalid.') from None
        if not all((config.host, config.user, config.password, config.sender, config.recipient)) or config.port not in (465, 587):
            raise DeliveryError('Mail configuration is incomplete or invalid.')
        return config


def deliver(config, subject, plain, html, *, attempts=3, delay=2):
    message = EmailMessage()
    message['Subject'], message['From'], message['To'] = subject, config.sender, config.recipient
    message.set_content(plain)
    message.add_alternative(html, subtype='html')
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    for attempt in range(attempts):
        try:
            if config.port == 465:
                client = smtplib.SMTP_SSL(config.host, config.port, timeout=30, context=context)
            else:
                client = smtplib.SMTP(config.host, config.port, timeout=30)
            with client:
                if config.port == 587:
                    client.ehlo()
                    client.starttls(context=context)
                    client.ehlo()
                client.login(config.user, config.password)
                client.send_message(message)
            return
        except smtplib.SMTPAuthenticationError:
            raise DeliveryError('Gmail authentication failed. Check or renew the app password; changing the Google account password revokes app passwords.') from None
        except (smtplib.SMTPException, OSError, ssl.SSLError):
            if attempt + 1 == attempts:
                raise DeliveryError('Mail delivery failed after three attempts. The report remains available locally.') from None
            time.sleep(delay)
