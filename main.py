# main.py

import base64
import json
import os
from typing import Dict, List

import httpx
from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="RBAC Proxy Service",
    description="Proxy + Role-based access control for MS1/MS2/MS3",
    version="1.0.0",
)

origins = [
    "http://localhost:5173",
    "https://storage.googleapis.com",
    "https://cloud-computing-478420-frontend.storage.googleapis.com",
    "https://storage.googleapis.com/cloud-computing-478420-frontend",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["ETag", "Location"],
)

MS1_BASE_URL = os.environ.get("MS1_BASE_URL")
MS2_BASE_URL = os.environ.get("MS2_BASE_URL")
MS3_BASE_URL = os.environ.get("MS3_BASE_URL")


def _fix_base64_padding(s: str) -> str:
    missing = len(s) % 4
    if missing:
        s += "=" * (4 - missing)
    return s


def decode_userinfo_header(userinfo_header: str) -> Dict:
    if not userinfo_header:
        raise HTTPException(status_code=401, detail="Missing user info header")

    try:
        padded = _fix_base64_padding(userinfo_header)
        decoded_bytes = base64.urlsafe_b64decode(padded.encode("utf-8"))
        decoded_str = decoded_bytes.decode("utf-8")
        claims = json.loads(decoded_str)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid user info header")

    return claims


def get_required_role(path: str) -> str:
    if path.startswith("/ms1"):
        return "ms1admin"
    if path.startswith("/ms2"):
        return "ms2admin"
    if path.startswith("/ms3"):
        return "ms3admin"
    return ""


def get_backend_base_url(path: str) -> str:
    if path.startswith("/ms1"):
        if not MS1_BASE_URL:
            raise HTTPException(status_code=500, detail="MS1_BASE_URL not configured")
        return MS1_BASE_URL
    if path.startswith("/ms2"):
        if not MS2_BASE_URL:
            raise HTTPException(status_code=500, detail="MS2_BASE_URL not configured")
        return MS2_BASE_URL
    if path.startswith("/ms3"):
        if not MS3_BASE_URL:
            raise HTTPException(status_code=500, detail="MS3_BASE_URL not configured")
        return MS3_BASE_URL

    raise HTTPException(status_code=500, detail="Unknown service prefix")


async def proxy_request(
    request: Request,
    backend_base_url: str,
    strip_prefix: str,
) -> Response:

    original_path = request.url.path  # e.g. /ms1/donors
    if not original_path.startswith(strip_prefix):
        raise HTTPException(status_code=500, detail="Path prefix mismatch")

    downstream_path = original_path[len(strip_prefix):]  # e.g. /donors
    if not downstream_path:
        downstream_path = "/"

    backend_base_url_clean = backend_base_url.rstrip("/")
    if not downstream_path.startswith("/"):
        downstream_path = "/" + downstream_path

    query_string = request.url.query
    if query_string:
        downstream_url = f"{backend_base_url_clean}{downstream_path}?{query_string}"
    else:
        downstream_url = f"{backend_base_url_clean}{downstream_path}"

    body = await request.body()

    headers = dict(request.headers)
    headers.pop("host", None)
    # headers.pop("authorization", None)

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.request(
                method=request.method,
                url=downstream_url,
                content=body,
                headers=headers,
                timeout=60.0,
            )
        except httpx.ConnectError:
            raise HTTPException(status_code=502, detail="Backend service unreachable")
        except httpx.ReadTimeout:
            raise HTTPException(status_code=504, detail="Backend service timeout")

    #（ ETag / 304 / etc）
    response_headers = dict(resp.headers)
    response_headers.pop("transfer-encoding", None)

    return Response(
        content=resp.content,
        status_code=resp.status_code,
        headers=response_headers,
        media_type=resp.headers.get("content-type"),
    )


async def handle_rbac_and_proxy(
    request: Request,
    x_apigateway_api_userinfo: str,
    strip_prefix: str,
) -> Response:

    claims = decode_userinfo_header(x_apigateway_api_userinfo)
    roles: List[str] = claims.get("roles", [])

    path = request.url.path  # e.g. /ms1/donors
    required_role = get_required_role(path)

    if required_role and required_role not in roles:
        raise HTTPException(
            status_code=403,
            detail=f"{required_role} role required to access this resource",
        )

    backend_base_url = get_backend_base_url(path)
    return await proxy_request(
        request=request,
        backend_base_url=backend_base_url,
        strip_prefix=strip_prefix,
    )


METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.api_route("/ms1", methods=METHODS)
async def ms1_root(
    request: Request,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms1",
    )


@app.api_route("/ms1/{full_path:path}", methods=METHODS)
async def ms1_proxy(
    request: Request,
    full_path: str,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms1",
    )


@app.api_route("/ms2", methods=METHODS)
async def ms2_root(
    request: Request,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms2",
    )


@app.api_route("/ms2/{full_path:path}", methods=METHODS)
async def ms2_proxy(
    request: Request,
    full_path: str,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms2",
    )


@app.api_route("/ms3", methods=METHODS)
async def ms3_root(
    request: Request,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms3",
    )


@app.api_route("/ms3/{full_path:path}", methods=METHODS)
async def ms3_proxy(
    request: Request,
    full_path: str,
    x_apigateway_api_userinfo: str = Header(None),
):
    return await handle_rbac_and_proxy(
        request=request,
        x_apigateway_api_userinfo=x_apigateway_api_userinfo,
        strip_prefix="/ms3",
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
