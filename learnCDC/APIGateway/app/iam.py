import httpx  
from fastapi import Request  


async def verify_request(  # IAM check wrapper
    request: Request,          # doi tuong request
    *,                         # chi cho phep keyword
    mode: str,                 # che do xac thuc
    header_name: str,          # ten header auth
    static_token: str,         # token co dinh
    introspect_url: str,       # endpoint introspect
    timeout_sec: int,          # timeout request
) -> bool:
    """
    Kiem tra xac thuc IAM cho request theo che do duoc chon.

    Tra ve:
        bool: True neu hop le, False neu khong dat dieu kien.
    """
    if mode == "none":                                    # bo qua xac thuc
        return True                                       # cho phep

    token = request.headers.get(header_name)              # lay token
    if not token:                                         # thieu token
        return False                                      # tu choi

    if mode == "static":                                  # che do token co dinh
        return token == static_token                      # so sanh token

    if mode == "introspect":                              # che do introspect
        if not introspect_url:                            # thieu endpoint
            return False                                  # tu choi
        try:                                              # goi mang
            async with httpx.AsyncClient(                 # tao client
                timeout=timeout_sec,
            ) as client:
                resp = await client.post(                 # goi introspect
                    introspect_url,
                    json={"token": token},
                )
                return resp.status_code == 200            # hop le neu 200
        except httpx.RequestError:                        # loi ket noi
            return False                                  # tu choi

    return False                                          # mac dinh tu choi
