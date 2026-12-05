from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.email_service import send_email_smtp
from app.schemas import CustomerEmailRequest, EmailSendRequest, EmailSendResponse

router = APIRouter(prefix="/emails", tags=["Emails"])


@router.post("/send", response_model=EmailSendResponse, status_code=status.HTTP_200_OK)
def send_custom_email(payload: EmailSendRequest):
    """Send a custom email to any email address via SMTP."""
    send_email_smtp(
        to_email=payload.to_email,
        subject=payload.subject,
        body=payload.body,
        html_body=payload.html_body,
    )
    return EmailSendResponse(to_email=payload.to_email, subject=payload.subject)


@router.post(
    "/customer/{customer_id}",
    response_model=EmailSendResponse,
    status_code=status.HTTP_200_OK,
)
def send_email_to_customer(
    customer_id: int,
    payload: CustomerEmailRequest,
    db: Session = Depends(get_db),
):
    """Look up a customer by ID and send an email to their registered email address."""
    customer = crud.get_customer(db, customer_id)
    if not customer.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Customer id={customer_id} does not have an email address.",
        )

    send_email_smtp(
        to_email=customer.email,
        subject=payload.subject,
        body=payload.body,
        html_body=payload.html_body,
    )
    return EmailSendResponse(to_email=customer.email, subject=payload.subject)
