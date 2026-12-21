"""Workspaces: the tenant boundary. A user only ever sees workspaces they own."""

from fastapi import APIRouter, Depends

from lib import bootstrap
from lib.ctx import Ctx, get_ctx
from models import models as m

router = APIRouter()


@router.get("/workspaces", response_model=m.WorkspaceList)
async def list_workspaces(ctx: Ctx = Depends(get_ctx)):
    # get_ctx also performs first-login bootstrap (create + seed demo data).
    return m.WorkspaceList(workspaces=ctx.workspaces, active_id=ctx.workspace.id)


@router.post("/workspaces", response_model=m.Workspace)
async def create_workspace(input: m.WorkspaceCreate, ctx: Ctx = Depends(get_ctx)):
    doc = await bootstrap.create_workspace(ctx.user_id, input.name.strip(), seed_demo=False)
    return m.Workspace(**doc)
