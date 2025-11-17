from fastapi import APIRouter, Body, Depends
from pydantic.networks import EmailStr

from app.api.deps import require_role
from app.models import Message, User, UserRole
from app.utils import generate_test_email, send_email

router = APIRouter(prefix="/utils", tags=["utils"])


@router.post(
    "/test-email/",
    status_code=201,
)
def test_email(
    email_to: EmailStr = Body(..., embed=True),
    current_user: User = Depends(require_role(UserRole.OWNER)),  # noqa: ARG001
) -> Message:
    """
    Test emails.
    """
    email_data = generate_test_email(email_to=email_to)
    send_email(
        email_to=email_to,
        subject=email_data.subject,
        html_content=email_data.html_content,
    )
    return Message(message="Test email sent")


@router.get("/health-check/")
async def health_check() -> bool:
    return True
