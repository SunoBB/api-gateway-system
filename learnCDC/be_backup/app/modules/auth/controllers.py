from typing import Union
from fastapi import APIRouter, Depends, Request, status
from asyncpg import Pool
from app.core.database import get_postgres
from app.core.dto import ErrorResponse, SuccessResponse
from app.deps.auth import AuthGuard
from app.deps.keycloak_auth import KeycloakAuthGuard
from app.modules.auth.repositories import AccountRepository
from app.modules.auth.services import AccountService
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    ForgotPasswordRequest,
    ProfileResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    ResetSecretKeyResponse,
    UserLoginRequest,
    UserLoginResponse,
    UserRegisterRequest,
    UserRegisterResponse,
    ResetPasswordRequest,
)

auth_controllers = APIRouter()


def get_account_repository(pool: Pool = Depends(get_postgres)):
    return AccountRepository(pool)


def get_account_service(
    request: Request,
    repository: AccountRepository = Depends(get_account_repository),
):
    return AccountService(repository, request)


@auth_controllers.post(
    "/auth/register",
    response_model=Union[SuccessResponse[UserRegisterResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def register(
    user_data: UserRegisterRequest,
    account_service: AccountService = Depends(get_account_service),
):
    return await account_service.register_user(user_data)


# TODO: Implement rate limiting
@auth_controllers.post(
    "/auth/login",
    response_model=Union[SuccessResponse[UserLoginResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def login(
    user_data: UserLoginRequest,
    account_service: AccountService = Depends(get_account_service),
):
    return await account_service.login_user(user_data)


@auth_controllers.post(
    "/auth/logout",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def logout(
    current_user: dict = Depends(AuthGuard()),
    account_service: AccountService = Depends(get_account_service),
):
    user_id = current_user["user_id"]
    return await account_service.logout_user(user_id)


@auth_controllers.post(
    "/auth/change-password",
    response_model=Union[SuccessResponse[ChangePasswordResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def change_password(
    password_data: ChangePasswordRequest,
    account_service: AccountService = Depends(get_account_service),
    current_user: dict = Depends(AuthGuard(["admin", "user"])),
):
    user_id = current_user["user_id"]
    return await account_service.change_user_password(user_id, password_data)


@auth_controllers.post(
    "/auth/forgot-password",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def forgot_password(
    request_data: ForgotPasswordRequest,
    account_service: AccountService = Depends(get_account_service),
):
    return await account_service.forgot_password(request_data)


@auth_controllers.post(
    "/auth/reset-password",
    response_model=Union[SuccessResponse[None], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def reset_password(
    request_data: ResetPasswordRequest,
    account_service: AccountService = Depends(get_account_service),
):
    return await account_service.reset_password(request_data)


@auth_controllers.post(
    "/auth/refresh-token",
    response_model=Union[SuccessResponse[RefreshTokenResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def refresh_token(
    token_data: RefreshTokenRequest,
    account_service: AccountService = Depends(get_account_service),
):
    return await account_service.refresh(token_data)


@auth_controllers.get(
    "/auth/profile",
    response_model=Union[SuccessResponse[ProfileResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def get_profile(
    account_server: AccountService = Depends(get_account_service),
    current_user: dict = Depends(AuthGuard(["admin", "user"])),
):
    user_id = current_user["user_id"]
    return await account_server.get_profile(user_id)


@auth_controllers.post(
    "/auth/reset-secret-key",
    response_model=Union[SuccessResponse[ResetSecretKeyResponse], ErrorResponse],
    status_code=status.HTTP_200_OK,
)
async def reset_secret_key(
    account_server: AccountService = Depends(get_account_service),
    current_user: dict = Depends(AuthGuard(["admin", "user"])),
):
    user_id = current_user["user_id"]
    return await account_server.reset_secret_key(user_id)


@auth_controllers.get(
    "/auth/keycloak/me",
    status_code=status.HTTP_200_OK,
)
async def keycloak_me(
    payload: dict = Depends(KeycloakAuthGuard()),
):
    return {
        "ok": True,
        "sub": payload.get("sub"),
        "preferred_username": payload.get("preferred_username"),
        "email": payload.get("email"),
        "roles": payload.get("realm_access", {}).get("roles", []),
        "raw": payload,
    }
