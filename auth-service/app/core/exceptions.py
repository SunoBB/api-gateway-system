from fastapi import HTTPException, status

class UnauthorizedException(HTTPException):
    def __init__(self, detail="Unauthorized"):
        super().__init__(status_code=401, detail=detail)

class ConflictException(HTTPException):
    def __init__(self, detail="Resource exists"):
        super().__init__(status_code=409, detail=detail)
