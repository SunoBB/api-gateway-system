from sqlalchemy.orm import Session
from app.core.security import hash_password, verify_password, create_access_token
from app.core.exceptions import UnauthorizedException, ConflictException
from .repositories import AuthRepository
from .schemas import UserRegister, UserLogin, TokenResponse
from .validators import validate_password_strength

class AuthService:
    def __init__(self, db: Session):
        self.repo = AuthRepository(db)
    
    def register(self, data: UserRegister) -> TokenResponse:
        validate_password_strength(data.password)
        
        if self.repo.get_by_email(data.email):
            raise ConflictException("Email already registered")
        
        hashed = hash_password(data.password)
        user = self.repo.create_user(data.email, data.full_name, hashed)
        
        token = create_access_token({"sub": user.email, "id": user.id})
        return TokenResponse(access_token=token)
    
    def login(self, data: UserLogin) -> TokenResponse:
        user = self.repo.get_by_email(data.email)
        
        if not user or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedException("Invalid credentials")
        
        token = create_access_token({"sub": user.email, "id": user.id})
        return TokenResponse(access_token=token)
