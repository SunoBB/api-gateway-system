from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
from loguru import logger

# load email host and port from environment variables
import os

EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
# load email credentials from environment variables
USER_MAIL = os.getenv("USER_MAIL", "")
USER_PASSWORD_MAIL = os.getenv("USER_PASSWORD_MAIL", "")


def setup_smtp_server():
    """Setup and return a configured SMTP server instance"""
    try:
        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        server.starttls()
        server.login(USER_MAIL, USER_PASSWORD_MAIL)
        return server
    except Exception as e:
        logger.error(f"Failed to setup SMTP server: {e}")


def send_email(to_email: str, subject: str, body: str, is_html: bool = False):
    """Send an email using the configured SMTP server"""
    try:
        message = MIMEMultipart()
        message["From"] = "your-email@gmail.com"
        message["To"] = to_email
        message["Subject"] = subject
        if is_html:
            mime_body = MIMEText(body, "html")
        else:
            mime_body = MIMEText(body, "plain")

        message.attach(mime_body)

        with setup_smtp_server() as server:
            server.send_message(message)

        logger.info(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
