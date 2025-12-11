import os
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool

from app.db import master_db
from app.services import OrganizationService
from app.schemas import OrgCreateRequest, OrgGetRequest, OrgUpdateRequest, AdminLoginRequest
from app.auth import create_access_token, get_current_admin

app = FastAPI(title="Multi-tenant Org Management")

org_service = OrganizationService(master_db["organizations"])


@app.post("/org/create")
async def create_org(payload: OrgCreateRequest):
    try:
        org = await run_in_threadpool(org_service.create_organization, payload.organization_name, payload.email, payload.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {
        "id": str(org["_id"]),
        "organization_name": org["organization_name"],
        "collection_name": org["collection_name"],
        "admin_email": org["admin"]["email"],
    }


@app.get("/org/get")
async def get_org(organization_name: str):
    org = await run_in_threadpool(org_service.get_organization, organization_name)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="organization not found")
    return {
        "id": str(org["_id"]),
        "organization_name": org["organization_name"],
        "collection_name": org["collection_name"],
        "admin_email": org["admin"]["email"],
    }


@app.put("/org/update")
async def update_org(payload: OrgUpdateRequest):
    try:
        org = await run_in_threadpool(org_service.update_organization, payload.organization_name, payload.new_organization_name, payload.email, payload.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="organization not found")
    return {
        "id": str(org["_id"]),
        "organization_name": org["organization_name"],
        "collection_name": org["collection_name"],
    }


@app.delete("/org/delete")
async def delete_org(organization_name: str, current_admin: dict = Depends(get_current_admin)):
    # confirm that the token's org matches requested org
    org = await run_in_threadpool(org_service.get_organization, organization_name)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="organization not found")
    if str(org["_id"]) != current_admin.get("org_id"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized to delete this organization")

    ok = await run_in_threadpool(org_service.delete_organization, organization_name)
    if not ok:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="failed to delete organization")
    return JSONResponse({"detail": "organization deleted"})


@app.post("/admin/login")
async def admin_login(payload: AdminLoginRequest):
    org = await run_in_threadpool(org_service.authenticate_admin, payload.email, payload.password)
    if not org:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")
    token = create_access_token({"admin_email": payload.email, "org_id": str(org["_id"])})
    return {"access_token": token, "token_type": "bearer"}
