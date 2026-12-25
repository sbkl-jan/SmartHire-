import re

from marshmallow import Schema, fields


PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{12,128}$"
)


def valid_name(value):
    return 2 <= len(value.strip()) <= 120


def valid_password(value):
    return PASSWORD_PATTERN.fullmatch(value) is not None


class RegistrationSchema(Schema):
    name = fields.String(required=True, validate=valid_name)
    email = fields.Email(required=True)
    password = fields.String(
        required=True,
        load_only=True,
        validate=valid_password,
    )


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class ProfileSchema(Schema):
    name = fields.String(required=True, validate=valid_name)
    email = fields.Email(required=True)


class PasswordChangeSchema(Schema):
    current_password = fields.String(required=True)
    new_password = fields.String(required=True, validate=valid_password)

