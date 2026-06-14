from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
from loguru import logger

# load email host and port from environment variables
import os
from dotenv import load_dotenv
load_dotenv()

EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
# load email credentials from environment variables
USER_MAIL = os.getenv("USER_MAIL", "")
USER_PASSWORD_MAIL = os.getenv("USER_PASSWORD_MAIL", "")


def setup_smtp_server():
    """
    Thiet lap va tra ve ket noi SMTP.

    Tra ve:
        smtplib.SMTP | None: Doi tuong SMTP neu thanh cong, None neu that bai.
    """
    try:
        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=10)
        server.starttls()
        server.login(USER_MAIL, USER_PASSWORD_MAIL)
        return server
    except smtplib.SMTPAuthenticationError as auth_error:
        logger.error(f"SMTP Auth failed: {auth_error}")
    except Exception as e:
        logger.error(f"Failed to setup SMTP server: {e}")
    return None  # Trả về rõ ràng để tránh `NoneType` error



def send_email(to_email: str, subject: str, body: str, is_html: bool = False):
    """
    Gui email qua SMTP da duoc cau hinh.

    Tra ve:
        bool: True neu gui thanh cong, False neu that bai.
    """
    try:
        message = MIMEMultipart()
        message["From"] = USER_MAIL
        message["To"] = to_email
        message["Subject"] = subject

        mime_body = MIMEText(body, "html" if is_html else "plain")
        message.attach(mime_body)

        smtp_server = setup_smtp_server()
        if smtp_server is None:
            logger.error("SMTP server is None. Aborting send_email.")
            return False

        with smtp_server as server:
            server.send_message(message)

        logger.info(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False
