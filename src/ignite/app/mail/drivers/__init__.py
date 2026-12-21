"""Mail drivers.

This module implements mail delivery drivers.
"""

from ignite.app.contracts.mailer import Mailer
from ignite.app.mail.drivers.log_mailer import LogMailer
from ignite.app.mail.drivers.resend_mailer import ResendMailer

__all__ = [
    "LogMailer",
    "Mailer",
    "ResendMailer",
]
