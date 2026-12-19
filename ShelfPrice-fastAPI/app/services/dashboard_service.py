"""Saved prompt dashboards (Postgres). Private to the owner unless shared,
in which case every signed-in user can open it; only the owner can change it."""
import json
from typing import List, Optional

from sqlalchemy import or_

from app.database import SessionLocal
from app.models.dashboard import Dashboard
from app.models.user import User
from app.services.analytics_service import clean_spec, execute
from app.services.auth_service import require_user
from app.services.dto import DashboardData
from app.services.errors import ForbiddenError, NotFoundError, ValidationError


def _uid(token: str) -> int:
    return int(require_user(token)["user"]["id"])


def _visible(db, uid: int, dashboard_id: int) -> Dashboard:
    d = db.get(Dashboard, dashboard_id)
    if not d or (d.owner_id != uid and not d.shared):
        raise NotFoundError("Dashboard not found")
    return d


def _owned(db, uid: int, dashboard_id: int) -> Dashboard:
    d = _visible(db, uid, dashboard_id)
    if d.owner_id != uid:
        raise ForbiddenError("Only the owner can change this dashboard")
    return d


def _info(db, d: Dashboard, uid: int) -> DashboardData:
    owner = db.get(User, d.owner_id)
    return DashboardData.from_row(d, owner.name if owner else "", d.owner_id == uid)


def _title(title: str) -> str:
    title = (title or "").strip()
    if not title:
        raise ValidationError("Give the dashboard a title")
    return title[:200]


class DashboardService:
    @staticmethod
    def save_dashboard(token: str, title: str, prompt: str, spec_json: str, shared: bool = False) -> DashboardData:
        uid = _uid(token)
        spec = clean_spec(json.loads(spec_json))
        with SessionLocal() as db:
            d = Dashboard(owner_id=uid, title=_title(title), prompt=(prompt or "").strip(),
                          spec=json.dumps(spec), shared=bool(shared))
            db.add(d)
            db.commit()
            db.refresh(d)
            return _info(db, d, uid)

    @staticmethod
    def update_dashboard(token: str, dashboard_id: int, title: Optional[str] = None,
                         spec_json: Optional[str] = None) -> DashboardData:
        uid = _uid(token)
        with SessionLocal() as db:
            d = _owned(db, uid, dashboard_id)
            if title is not None:
                d.title = _title(title)
            if spec_json is not None:
                d.spec = json.dumps(clean_spec(json.loads(spec_json)))
            db.commit()
            db.refresh(d)
            return _info(db, d, uid)

    @staticmethod
    def list_dashboards(token: str) -> List[DashboardData]:
        """The caller's dashboards, then ones others have shared. Newest first."""
        uid = _uid(token)
        with SessionLocal() as db:
            rows = (db.query(Dashboard).filter(or_(Dashboard.owner_id == uid, Dashboard.shared.is_(True)))
                    .order_by((Dashboard.owner_id != uid), Dashboard.updated_at.desc()).all())
            return [_info(db, d, uid) for d in rows]

    @staticmethod
    def open_dashboard(token: str, dashboard_id: int) -> str:
        """The saved plan with fresh data from ClickHouse. Returns JSON."""
        uid = _uid(token)
        with SessionLocal() as db:
            d = _visible(db, uid, dashboard_id)
            info = _info(db, d, uid)
            spec = json.loads(d.spec)
        result = execute(spec)
        result.update(id=info.id, title=info.title, prompt=info.prompt, shared=info.shared,
                      is_owner=info.is_owner, owner_name=info.owner_name)
        return json.dumps(result)

    @staticmethod
    def set_shared(token: str, dashboard_id: int, shared: bool) -> DashboardData:
        uid = _uid(token)
        with SessionLocal() as db:
            d = _owned(db, uid, dashboard_id)
            d.shared = bool(shared)
            db.commit()
            db.refresh(d)
            return _info(db, d, uid)

    @staticmethod
    def delete_dashboard(token: str, dashboard_id: int) -> bool:
        uid = _uid(token)
        with SessionLocal() as db:
            db.delete(_owned(db, uid, dashboard_id))
            db.commit()
            return True
