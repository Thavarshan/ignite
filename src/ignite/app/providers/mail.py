"""Mail service provider.

This module implements the mail service provider.
"""

from dishka import Provider, Scope

from ignite.app.contracts.mailer import Mailer
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.mail.drivers import LogMailer, ResendMailer
from ignite.app.support.repository import Config


class MailServiceProvider(Provider):
    """Bind the configured mail transport.

    The configured mail transport is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.mailer, scope=Scope.APP)

    def mailer(self, config: Config) -> Mailer:
        """Provide the configured mail transport.

        Args:
            config: Application configuration.

        Returns:
            The configured mail transport.
        """
        driver = config.require_str("mail.default").lower()
        if driver == "log":
            return LogMailer()
        if driver != "resend":
            message = f"{driver!r} is not one of: log, resend."
            raise InvalidConfigError(key="mail.default", reason=message)

        return ResendMailer(
            api_key=config.get_str("mail.resend.api_key"),
            sender=config.require_str("mail.from"),
            base_url=config.require_str("mail.resend.base_url"),
        )
