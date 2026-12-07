from pydantic import ValidationError
from app.schemas import RecipientInput


def validate_recipient(data: dict) -> tuple[RecipientInput | None, str | None]:
    try:
        return RecipientInput.model_validate(data), None
    except (ValidationError, TypeError, ValueError) as exc:
        details = getattr(exc, "errors", lambda: [])()
        if details:
            message = "; ".join(" ".join(str(x) for x in item.get("loc", ())) + ": " + item.get("msg", "Invalid value") for item in details)
        else:
            message = str(exc)
        return None, message
