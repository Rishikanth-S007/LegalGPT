from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User

router = APIRouter()


class GoogleLoginRequest(BaseModel):
    credential: str


@router.post("/google")
def google_login(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    # The old code read os.getenv("GOOGLE_CLIENT_ID"), which is None unless exported; with no
    # audience, google-auth skips the audience check and accepts a token minted for any app.
    if not settings.google_client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured.")
    try:
        idinfo = id_token.verify_oauth2_token(
            data.credential, google_requests.Request(), settings.google_client_id
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid Google token.")

    if not idinfo.get("email_verified"):
        raise HTTPException(status_code=400, detail="Google account email is not verified.")

    email = idinfo["email"]
    name = idinfo.get("name", email.split("@")[0])
    picture = idinfo.get("picture", "")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, username=name, hashed_password="GOOGLE_OAUTH_USER",
                    is_google_user=True, picture=picture)
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(
        data={"sub": user.email}, expires_delta=timedelta(hours=settings.jwt_expiration_hours)
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "name": user.username, "email": user.email, "picture": picture},
    }
