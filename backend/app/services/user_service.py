from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.user import UserRepository
from backend.app.models.user import User
from backend.app.schemas.user import UserCreate, UserUpdate, UserResponse


class UserService:
    """Business logic for users."""

    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(User, session)

    async def create_user(self, user_in: UserCreate) -> UserResponse:
        """Create new user."""
        # Check if username exists
        existing = await self.user_repo.get_by_username(user_in.username)
        if existing:
            raise ValueError(f"Username '{user_in.username}' already exists")

        # Check if email exists
        existing = await self.user_repo.get_by_email(user_in.email)
        if existing:
            raise ValueError(f"Email '{user_in.email}' already exists")

        # Create user (password hashing will be added later)
        user_data = user_in.model_dump(exclude={"password"})
        user = await self.user_repo.create(user_data)

        return UserResponse.model_validate(user)

    async def get_user(self, user_id: int) -> Optional[UserResponse]:
        """Get user by ID."""
        user = await self.user_repo.get(user_id)
        if user:
            return UserResponse.model_validate(user)
        return None

    async def get_users(
            self,
            active_only: bool = True,
            skip: int = 0,
            limit: int = 100
    ) -> List[UserResponse]:
        """Get list of users."""
        if active_only:
            users = await self.user_repo.get_active_users(skip, limit)
        else:
            users = await self.user_repo.get_multi(skip, limit)

        return [UserResponse.model_validate(user) for user in users]

    async def update_user(
            self,
            user_id: int,
            user_in: UserUpdate
    ) -> Optional[UserResponse]:
        """Update user."""
        user = await self.user_repo.get(user_id)
        if not user:
            return None

        # Check email uniqueness if being updated
        if user_in.email and user_in.email != user.email:
            existing = await self.user_repo.get_by_email(user_in.email)
            if existing:
                raise ValueError(f"Email '{user_in.email}' already exists")

        updated_user = await self.user_repo.update(
            user, user_in.model_dump(exclude_unset=True)
        )
        return UserResponse.model_validate(updated_user)

    async def delete_user(self, user_id: int) -> bool:
        """Delete user."""
        return await self.user_repo.delete(user_id)
