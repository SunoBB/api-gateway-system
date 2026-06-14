from sqlalchemy.orm import Session
from .repositories import UserRepository
from .schemas import UserCreate, UserUpdate, UserResponse
from typing import List

class UserService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)
    
    def get_users(self, skip: int = 0, limit: int = 100) -> List[UserResponse]:
        users = self.repo.get_all(skip, limit)
        return [UserResponse.from_orm(u) for u in users]
    
    def get_user(self, user_id: int) -> UserResponse:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise ValueError("User not found")
        return UserResponse.from_orm(user)
    
    def create_user(self, data: UserCreate) -> UserResponse:
        user = self.repo.create(data.email, data.full_name)
        return UserResponse.from_orm(user)
    
    def update_user(self, user_id: int, data: UserUpdate) -> UserResponse:
        user = self.repo.update(user_id, data.full_name)
        if not user:
            raise ValueError("User not found")
        return UserResponse.from_orm(user)
    
    def delete_user(self, user_id: int):
        if not self.repo.delete(user_id):
            raise ValueError("User not found")
