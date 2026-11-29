import secrets
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from app.core.config import settings

security = HTTPBasic()


def exigir_autenticacao(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    user_ok = secrets.compare_digest(credentials.username.encode("utf8"), settings.panel_user.encode("utf8"))
    pass_ok = secrets.compare_digest(credentials.password.encode("utf8"), settings.panel_pass.encode("utf8"))
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais invalidas",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def exigir_rede_local(request: Request) -> None:
    ip = request.client.host if request.client else ""
    if not (
        ip.startswith("192.168.")
        or ip.startswith("10.")
        or ip.startswith("172.")
        or ip in ("127.0.0.1", "::1", "testclient")
    ):
        raise HTTPException(status_code=403, detail="Acesso permitido apenas na rede local (LAN)")