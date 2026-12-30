class Forbidden(Exception):
    pass


class BadRequest(Exception):
    pass


class Session:
    """The signed-in user, built from a verified token by the gateway."""

    def __init__(self, tenant, role):
        self.tenant = tenant
        self.role = role


def require_role(session, *roles):
    if session.role not in roles:
        raise Forbidden(session.role)
