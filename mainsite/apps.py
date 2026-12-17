from django.apps import AppConfig
from django.contrib.auth.validators import (
    ASCIIUsernameValidator,
    UnicodeUsernameValidator,
)
from django.core.validators import EmailValidator

 
class MainsiteConfig(AppConfig):
    name = "mainsite"

    def ready(self):
        from django.contrib.auth.models import User

        username_field = User._meta.get_field("username")
        username_field.validators = [
            validator
            for validator in username_field.validators
            if not isinstance(
                validator,
                (ASCIIUsernameValidator, UnicodeUsernameValidator),
            )
        ]
        username_field.validators.append(EmailValidator())
        username_field.help_text = (
            "Enter a valid email address. The username is the login email."
        )