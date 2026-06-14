import os
import json
import traceback
from typing import Union
from uuid import UUID
from jose import JWTError
from fastapi import Request
from app.core.dto import ErrorResponse, SuccessResponse
from app.core.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
    create_access_token,
    create_refresh_token,
    hash_password_with_salt,
    verify_password_with_salt,
    verify_token,
)
from app.modules.auth.repositories import AccountRepository
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    ForgotPasswordRequest,
    ProfileResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ResetSecretKeyResponse,
    UserLoginResponse,
    UserRegisterRequest,
    UserLoginRequest,
    UserRegisterResponse,
)

from app.core.mail import send_email

from fastapi import status
from app.core.utils import (
    error_response,
    generate_salt,
    generate_secret_key,
    get_ip,
    success_response,
)
from loguru import logger
from app.modules.auth.validators import (
    validate_change_password,
    validate_refresh_token,
    validate_reset_password,
    validate_user_register,
    validate_user_login,
)
from dotenv import load_dotenv
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM = os.getenv("ALGORITHM", "")
INTERNAL_SERVER_ERROR_MESSAGE = os.getenv("INTERNAL_SERVER_ERROR_MESSAGE", "Internal server error")
USER_NOT_FOUND_MESSAGE = "User not found"


class AccountService:

    def __init__(self, repository: AccountRepository, request: Request):
        self.repository = repository
        self.request = request

    @staticmethod
    def _normalize_role(role: str) -> str:
        """Normalize various role labels to canonical: admin | mod | user"""
        r = (role or "").lower().strip()
        if r in ("moderator", "mod", "staff"):
            return "mod"
        if r in ("administrator", "admin"):
            return "admin"
        return "user" if r == "user" else r

    async def register_user(
        self,
        user_data: UserRegisterRequest,
    ) -> Union[SuccessResponse[UserRegisterResponse], ErrorResponse]:
        logger.debug(f"Register user: {user_data.user_name}")

        validation_errors = validate_user_register(user_data)
        if validation_errors:
            return validation_errors

        try:
            existing_user = await self.repository.find_user_by_email_or_username(
                user_data.email, user_data.user_name
            )

            if existing_user:
                logger.debug(f"User already exists: {existing_user.email}")
                return error_response(
                    message="User registration failed",
                    code="AUTH_001",
                    errors=[
                        {
                            "field": (
                                "email"
                                if existing_user.email == user_data.email
                                else "user_name"
                            ),
                            "message": (
                                "Email already exists"
                                if existing_user.email == user_data.email
                                else "Username already exists"
                            ),
                        }
                    ],
                    details={"context": "registration"},
                )
            
            salt = generate_salt()
            user = await self.repository.create_user(
                user_data.user_name,
                user_data.email,
                hash_password_with_salt(user_data.password, salt),
                user_data.phone_number,
                get_ip(self.request),
                generate_secret_key(),
                salt,
            )
            
            user_id = str(user.id)
            # Normalize role to canonical (admin/mod/user) for FE stability
            normalized_role = self._normalize_role(user.role_name)
            access_token = create_access_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "role": normalized_role,
                    "user_name": user.user_name,
                }
            )
            refresh_token = create_refresh_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "role": normalized_role,
                    "user_name": user.user_name,
                }
            )
            
            # Store tokens in database instead of Redis
            await self.repository.store_user_tokens(
                user_id, 
                access_token, 
                refresh_token
            )
            
            logger.debug(f"User created successfully: {user.email}")
            response = UserRegisterResponse(
                id=str(user.id),
                user_name=user.user_name,
                email=user.email,
                phone_number=user.phone_number,
                access_token=access_token,
                refresh_token=refresh_token,
                role=normalized_role,
            ).model_dump()
            
            return success_response(
                message="User registered successfully",
                code="AUTH_002",
                response_code=status.HTTP_200_OK,
                data=response,
            )

        except Exception as e:
            logger.error(f"Error during registration: {e}")
            return error_response(
                message="Registration failed",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="AUTH_003",
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "registration"},
            )

    async def login_user(
        self, user_data: UserLoginRequest
    ) -> Union[SuccessResponse[UserLoginResponse], ErrorResponse]:
        logger.debug(f"Login user: {user_data.user_name}")
        try:
            validation_errors = validate_user_login(user_data)
            if validation_errors:
                return validation_errors

            user = await self.repository.find_user_by_username(user_data.user_name)
            if not user:
                return error_response(
                    message="Authentication failed",
                    code="AUTH_004",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[
                        {
                            "field": "credentials",
                            "message": "Invalid username or password",
                        }
                    ],
                    details={"context": "login", "attempts_remaining": 3},
                )

            if not user.role_name:
                return error_response(
                    message="User role not found",
                    code="AUTH_005",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "role", "message": "User role not found"}],
                    details={"context": "login"},
                )

            if user.is_locked:
                return error_response(
                    message="Account locked",
                    code="AUTH_006",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[
                        {
                            "field": "account",
                            "message": "Your account has been locked. Please contact support.",
                        }
                    ],
                    details={"context": "login"},
                )

            if not verify_password_with_salt(
                user_data.password, user.password, str(user.salt)
            ):
                return error_response(
                    message="Authentication failed",
                    code="AUTH_007",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[
                        {
                            "field": "credentials",
                            "message": "Invalid username or password",
                        }
                    ],
                    details={"context": "login", "attempts_remaining": 2},
                )

            user_id = str(user.id)
            role = self._normalize_role(str(user.role_name))
            
            access_token = create_access_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "user_name": user.user_name,
                    "role": role,
                }
            )
            refresh_token = create_refresh_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "user_name": user.user_name,
                    "role": role,
                }
            )
            
            # Store tokens in database instead of Redis
            await self.repository.store_user_tokens(
                user_id, 
                access_token, 
                refresh_token
            )
            
            logger.debug(f"Login success for user_id: {user.id}")
            response = UserLoginResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                role=role,
                token_type="Bearer",
            ).model_dump()
            
            return success_response(
                message="Login successful",
                code="AUTH_008",
                response_code=status.HTTP_200_OK,
                data=response,
            )

        except Exception as e:
            logger.error(f"Error during login: {e}")
            return error_response(
                message="Login failed",
                code="AUTH_009",
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "login"},
            )

    async def logout_user(
        self, user_id: str
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        logger.debug(f"Logging out user: {user_id}")
        try:
            # Remove tokens from database
            await self.repository.remove_user_tokens(user_id)

            return success_response(
                message="Logged out successfully",
                code="AUTH_010",
                response_code=status.HTTP_200_OK,
            )

        except Exception as e:
            logger.error(f"Error during logout: {e}")
            return error_response(
                message="Logout failed",
                code="AUTH_011",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "logout"},
            )

    async def reset_password(
        self, request_data: ResetPasswordRequest
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        logger.debug(f"Processing password reset request: {request_data.email}")
        try:
            validation_errors = validate_reset_password(
                request_data.new_password,
                request_data.password_confirm,
                request_data.email,
            )
            if validation_errors:
                return validation_errors
                
            user = await self.repository.find_user_by_email(request_data.email)
            if not user:
                logger.debug(f"User not exists with mail: {request_data.email}")
                return success_response(
                    message="Password reset instructions have been sent if an account with that email exists.",
                    code="AUTH_012",
                    response_code=status.HTTP_200_OK,
                    data=None,
                )
                
            user_id = str(user.id)
            
            # Verify OTP from database instead of Redis
            if not await self.repository.verify_otp(user_id, request_data.otp):
                logger.debug("OTP not valid")
                return error_response(
                    message="Invalid OTP",
                    code="AUTH_013",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "otp", "message": "Invalid or expired OTP"}],
                    details={"context": "password_reset"},
                )
                
            salt = generate_salt()
            await self.repository.update_user_password(
                user_id,
                hash_password_with_salt(request_data.new_password, salt),
                salt,
            )
            
            # Remove all tokens from database (force re-login)
            await self.repository.remove_user_tokens(user_id)
            
            logger.debug("Password changed successfully")
            return success_response(
                message="Password has been reset successfully",
                code="AUTH_014",
                response_code=status.HTTP_200_OK,
                data=None,
            )
            
        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return error_response(
                message="Password reset failed",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="AUTH_015",
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "password_reset"},
            )

    async def refresh(
        self, token_data: RefreshTokenRequest
    ) -> Union[SuccessResponse[UserLoginResponse], ErrorResponse]:
        logger.debug("Refreshing user token")
        try:
            validation_errors = validate_refresh_token(token_data)
            if validation_errors:
                return validation_errors

            refresh_token = token_data.refresh_token
            
            # Verify token from database instead of Redis
            token_info = await self.repository.verify_refresh_token(refresh_token)
            if not token_info:
                return error_response(
                    message="Invalid refresh token",
                    code="AUTH_016",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "token", "message": "Invalid or expired refresh token"}],
                    details={"context": "refresh_token"},
                )

            # Ensure consistent string type for user_id (verify_refresh_token returns text)
            user_id = str(token_info.get("user_id"))
            email = token_info.get("email")
            user_name = token_info.get("user_name")
            role = self._normalize_role(token_info.get("role"))

            # Validate token data
            if not all([user_id, email, user_name, role]):
                return error_response(
                    message="Invalid token data",
                    code="AUTH_017",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "token", "message": "Invalid token data"}],
                    details={"context": "refresh_token"},
                )

            # Get user from database to get latest data
            user = await self.repository.get_user_by_id(UUID(user_id))
            if not user:
                return error_response(
                    message=USER_NOT_FOUND_MESSAGE,
                    code="AUTH_018",
                    errors=[{"field": "user", "message": USER_NOT_FOUND_MESSAGE}],
                    details={"context": "refresh_token"},
                )

            # Generate new tokens
            new_access_token = create_access_token(
                data={
                    "sub": email,
                    "user_id": user_id,
                    "user_name": user_name,
                    "role": role,
                }
            )
            new_refresh_token = create_refresh_token(
                data={
                    "sub": email,
                    "user_id": user_id,
                    "user_name": user_name,
                    "role": role,
                }
            )

            # Update tokens in database
            await self.repository.store_user_tokens(
                user_id, 
                new_access_token, 
                new_refresh_token
            )

            try:
                response_data = UserLoginResponse(
                    access_token=new_access_token,
                    refresh_token=new_refresh_token,
                    role=role,
                    token_type="Bearer",
                ).model_dump()
                
                return success_response(
                    message="Tokens refreshed successfully",
                    code="AUTH_019",
                    response_code=status.HTTP_200_OK,
                    data=response_data,
                )
                
            except Exception as e:
                logger.error(f"Error creating response: {traceback.print_exc()}")
                return error_response(
                    message="Token refresh failed",
                    code="AUTH_020",
                    response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    errors=[
                        {"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}
                    ],
                    details={"context": "token_refresh"},
                )

        except JWTError as e:
            logger.error(f"JWT Error refreshing token: {traceback.print_exc()}")
            return error_response(
                message="Invalid refresh token",
                code="AUTH_021",
                errors=[{"field": "token", "message": "Invalid refresh token"}],
                details={"context": "refresh_token"},
            )
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return error_response(
                message="Token refresh failed",
                code="AUTH_022",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "token_refresh"},
            )

    async def forgot_password(
        self, request_data: ForgotPasswordRequest
    ) -> Union[SuccessResponse[None], ErrorResponse]:
        logger.debug(f"Processing forgot password request: {request_data.email}")
        try:
            if not request_data.email:
                logger.debug(f"Email is required")
                return error_response(
                    message="Email is required",
                    code="AUTH_023",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[{"field": "email", "message": "Email is required"}],
                    details={"context": "forgot_password"},
                )
                
            user = await self.repository.find_user_by_email(request_data.email)
            if user:
                # Store OTP in database instead of Redis
                otp = await self.repository.generate_and_store_otp(str(user.id))
                
                body = f"""
                        <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f0f2f5; margin: 0; padding: 40px;">
                            <div style="max-width: 600px; margin: auto; background-color: #ffffff; border-radius: 16px; padding: 40px 32px; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.05);">
                    
                            <!-- Header -->
                            <div style="text-align: center; margin-bottom: 36px;">
                                <h2 style="color: #1CC1AE; margin: 20px 0 0; font-size: 28px; font-weight: 700; letter-spacing: 0.4px; display: flex; align-items: center; justify-content: center; gap: 10px;">
                                    <span style="font-size: 32px; line-height: 1;">Password Reset Request</span>
                                </h2>
                            </div>

                            <!-- Greeting -->
                            <p style="font-size: 17px; color: #222; margin-bottom: 10px;">Hi <strong>{user.user_name}</strong>,</p>
                            <p style="font-size: 16px; color: #444; margin-bottom: 26px; line-height: 1.6;">
                            You recently requested to reset your password. Please use the following OTP to complete the process:
                            </p>

                            <!-- OTP Section -->
                            <div style="text-align: center; margin: 36px 0;">
                            <span style="display: inline-block; font-size: 34px; font-weight: 700; background: #1CC1AE; color: #fff; padding: 20px 52px; border-radius: 12px; box-shadow: 0 4px 12px rgba(28,193,174,0.2); letter-spacing: 2px;">
                                {otp}
                            </span>
                            </div>

                            <!-- OTP Validity -->
                            <p style="font-size: 16px; color: #555; text-align: center; margin-bottom: 10px;">
                            This OTP is valid for <strong>5 minutes</strong>.
                            </p>

                            <!-- Note -->
                            <p style="font-size: 14px; color: #888; text-align: center; margin-bottom: 36px; line-height: 1.6;">
                            If you didn't request a password reset, no further action is required. You can safely ignore this email.
                            </p>

                            <hr style="border: none; border-top: 1px solid #eee; margin: 36px 0;">

                            <!-- Footer -->
                            <p style="font-size: 15px; color: #333; text-align: left; margin: 0;">
                            Best regards,<br>
                            <strong>Your App Team</strong>
                            </p>
                        </div>
                </body>
                """

                try:
                    send_email(
                        request_data.email,
                        "Password Reset Request",
                        body,
                        True,
                    )
                except Exception as e:
                    logger.error(f"Error sending email to {request_data.email}: {e}")
                    
            return success_response(
                message="If an account exists with this email, you will receive password reset instructions",
                response_code=status.HTTP_200_OK,
                code="AUTH_024",
                data=None,
            )
        except Exception as e:
            logger.error(f"Error in forgot password flow: {e}")
            return error_response(
                message="Forgot password request failed",
                code="AUTH_025",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "forgot_password"},
            )

    async def get_profile(
        self, user_id: str
    ) -> Union[SuccessResponse[ProfileResponse], ErrorResponse]:
        logger.debug(f"Getting user profile: {user_id}")
        try:
            # Get user data from database instead of Redis
            user = await self.repository.get_user_by_id(UUID(user_id))
            if not user:
                return error_response(
                    message="User not found",
                    code="AUTH_404",
                    response_code=status.HTTP_404_NOT_FOUND,
                )
                
            profile = ProfileResponse(
                user_id=user_id,
                email=user.email,
                user_name=user.user_name,
                phone_number=user.phone_number,
                role=user.role_name,
                secret_key=user.secret_key,
            )
            
            return success_response(
                message="Profile retrieved successfully",
                code="AUTH_026",
                response_code=status.HTTP_200_OK,
                data=profile.model_dump(),
            )

        except Exception as e:
            logger.error(f"Error getting profile: {e}")
            return error_response(
                message="Failed to get profile",
                code="AUTH_027",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "get_profile"},
            )

    async def change_user_password(
        self, user_id: str, password_data: ChangePasswordRequest
    ) -> Union[SuccessResponse[ChangePasswordResponse], ErrorResponse]:
        logger.debug(f"Changing user password: {user_id}")
        try:
            validation_errors = validate_change_password(password_data)
            if validation_errors:
                return validation_errors

            user = await self.repository.get_user_by_id(UUID(user_id))
            if not user:
                return error_response(
                    message=USER_NOT_FOUND_MESSAGE,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="AUTH_028",
                    errors=[{"field": "user", "message": USER_NOT_FOUND_MESSAGE}],
                    details={"context": "change_password"},
                )

            if user.is_locked:
                return error_response(
                    message="Account locked",
                    code="AUTH_029",
                    response_code=status.HTTP_400_BAD_REQUEST,
                    errors=[
                        {
                            "field": "account",
                            "message": "Your account has been locked. Please contact support.",
                        }
                    ],
                    details={"context": "change_password"},
                )

            # Verify old password
            if not verify_password_with_salt(
                password_data.current_password, user.password, str(user.salt)
            ):
                return error_response(
                    message="Current password is incorrect",
                    code="AUTH_030",
                    errors=[
                        {
                            "field": "current_password",
                            "message": "Current password is incorrect",
                        }
                    ],
                    details={"context": "change_password"},
                )

            # Update password
            salt = generate_salt()
            await self.repository.update_user_password(
                user_id,
                hash_password_with_salt(password_data.new_password, salt),
                salt,
            )

            # Generate new tokens
            access_token = create_access_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "user_name": user.user_name,
                    "role": user.role_name,
                }
            )
            refresh_token = create_refresh_token(
                data={
                    "sub": user.email,
                    "user_id": user_id,
                    "user_name": user.user_name,
                    "role": user.role_name,
                }
            )

            # Store tokens in database instead of Redis
            await self.repository.store_user_tokens(
                user_id, 
                access_token, 
                refresh_token
            )

            # Create response data
            response_data = ChangePasswordResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                role=user.role_name,
                type_token="Bearer",
            ).model_dump()

            return success_response(
                message="Password changed successfully",
                code="AUTH_031",
                response_code=status.HTTP_200_OK,
                data=response_data,
            )

        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return error_response(
                message="Password change failed",
                code="AUTH_032",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "change_password"},
            )

    async def reset_secret_key(
        self, user_id: str
    ) -> Union[SuccessResponse[ResetSecretKeyResponse], ErrorResponse]:
        logger.debug(f"Resetting secret key for user: {user_id}")
        try:
            user = await self.repository.get_user_by_id(UUID(user_id))
            if not user:
                return error_response(
                    message=USER_NOT_FOUND_MESSAGE,
                    response_code=status.HTTP_400_BAD_REQUEST,
                    code="AUTH_033",
                    errors=[{"field": "user", "message": USER_NOT_FOUND_MESSAGE}],
                    details={"context": "reset_secret_key"},
                )
                
            new_secret_key = generate_secret_key()
            await self.repository.update_user_secret_key(user_id, new_secret_key)
            
            return success_response(
                data=ResetSecretKeyResponse(secret_key=new_secret_key),
                message="Secret key reset successfully",
                code="AUTH_034",
                response_code=status.HTTP_200_OK,
            )
        except Exception as e:
            logger.error(f"Error resetting secret key: {e}")
            return error_response(
                message="Failed to reset secret key",
                code="AUTH_035",
                response_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors=[{"field": "system", "message": INTERNAL_SERVER_ERROR_MESSAGE}],
                details={"context": "reset_secret_key"},
            )
