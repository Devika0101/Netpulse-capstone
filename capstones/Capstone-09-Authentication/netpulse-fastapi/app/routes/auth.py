from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES
from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post(
	"/login",
	response_model=TokenResponse,
	responses={401: {"description": "Invalid username or password."}},
)
def login(
	data: LoginRequest,
	session: Session = Depends(get_session, scope="function"),
) -> TokenResponse:
	user = session.scalar(select(UserRow).where(UserRow.username == data.username))
	hashed_password = user.hashed_password if user is not None else DUMMY_PASSWORD_HASH
	password_matches = verify_password(data.password, hashed_password)
	if user is None or not user.is_active or not password_matches:
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Invalid username or password",
			headers={"WWW-Authenticate": "Bearer"},
		)

	return TokenResponse(
		access_token=create_access_token(user.username),
		expires_in=JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
	)


@router.get("/me", response_model=UserResponse)
def get_profile(
	current_user: UserRow = Depends(get_current_user),
) -> UserResponse:
	return UserResponse.model_validate(current_user)