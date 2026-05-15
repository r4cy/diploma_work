import uuid


def new_uuid() -> uuid.UUID:
    return uuid.uuid4()


def str_uuid() -> str:
    return str(uuid.uuid4())
