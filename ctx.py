"""Request context: the signed-in principal plus the active workspace, derived
server-side only. Every feature router takes `Ctx` and filters by
`ctx.workspace.id` — the mandatory scope that keeps workspaces isolated."""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request

from clerk_auth import require_user
from lib import bootstrap
from lib.db import db
from models.models import Workspace


@dataclass
class Ctx:
    user_id: str
    workspace: Workspace
    workspaces: list[Workspace]


async def get_ctx(request: Request, user: dict = Depends(require_user)) -> Ctx:
    docs = await db.workspaces.find(
        {"owner_id": user["user_id"]}, {"_id": 0}
    ).sort("created_at", 1).to_list(100)
    if not docs:
        # First sign-in: create the user's workspace, seeded with demo history.
        doc = await bootstrap.create_workspace(user["user_id"], "My Workspace", seed_demo=True)
        docs = [doc]

    header = request.headers.get("X-Workspace-Id", "").strip()
    if header:
        active = next((d for d in docs if d["id"] == header), None)
        if active is None:
            # A workspace the caller does not own is invisible, not forbidden.
            raise HTTPException(status_code=404, detail="Workspace not found")
    else:
        active = docs[0]

    return Ctx(
        user_id=user["user_id"],
        workspace=Workspace(**active),
        workspaces=[Workspace(**d) for d in docs],
    )
