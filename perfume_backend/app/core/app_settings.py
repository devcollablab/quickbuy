from sqlalchemy.orm import Session
from app.models import AppSetting


def get_setting(
    db: Session,
    key: str,
    default=None
):
    """
    Returns the setting value for the given key.

    Example:
        get_setting(db, "RETURN_FEE", 99)

    If the key doesn't exist, the default value is returned.
    """

    setting = (
        db.query(AppSetting)
        .filter(AppSetting.key == key)
        .first()
    )

    if setting:
        return setting.value

    return default