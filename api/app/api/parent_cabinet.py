from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db.session import get_session
from app.api.deps import get_current_parent
from app.models.models import Parent, Player, PlayerOwnership, Result, Test
from app.schemas.parent import (
    PlayerCardResponse, ResultResponse, ProgressResponse, ProgressPoint,
)

router = APIRouter(prefix="/me", tags=["parent-cabinet"])


def _get_owned_player(parent: Parent, session: Session) -> Player:
    ownership = session.exec(
        select(PlayerOwnership).where(
            PlayerOwnership.parent_id == parent.id,
            PlayerOwnership.status == "verified",
        )
    ).first()
    if not ownership:
        raise HTTPException(status_code=404, detail="Игрок не привязан к аккаунту")
    player = session.get(Player, ownership.player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Игрок не найден")
    return player


@router.get("/player", response_model=PlayerCardResponse)
def get_my_player(
    parent: Parent = Depends(get_current_parent),
    session: Session = Depends(get_session),
):
    return _get_owned_player(parent, session)


@router.get("/player/results", response_model=list[ResultResponse])
def get_my_results(
    parent: Parent = Depends(get_current_parent),
    session: Session = Depends(get_session),
):
    player = _get_owned_player(parent, session)
    results = session.exec(
        select(Result).where(Result.player_id == player.id).order_by(Result.test_date.desc())
    ).all()

    test_ids = {r.test_id for r in results}
    tests = session.exec(select(Test).where(Test.id.in_(test_ids))).all()
    tmap = {t.id: t for t in tests}

    return [
        ResultResponse(
            test_name=tmap[r.test_id].name,
            section=tmap[r.test_id].section,
            physical_quality=tmap[r.test_id].physical_quality,
            test_date=r.test_date,
            value=float(r.value),
            unit=tmap[r.test_id].unit,
        )
        for r in results
    ]


@router.get("/player/progress", response_model=list[ProgressResponse])
def get_my_progress(
    parent: Parent = Depends(get_current_parent),
    session: Session = Depends(get_session),
):
    player = _get_owned_player(parent, session)
    results = session.exec(
        select(Result).where(Result.player_id == player.id).order_by(Result.test_date)
    ).all()

    by_test: dict[int, list[Result]] = {}
    for r in results:
        by_test.setdefault(r.test_id, []).append(r)

    test_ids = list(by_test.keys())
    tests = session.exec(select(Test).where(Test.id.in_(test_ids))).all()
    tmap = {t.id: t for t in tests}

    return [
        ProgressResponse(
            test_id=tid,
            test_name=tmap[tid].name,
            points=[ProgressPoint(date=r.test_date, value=float(r.value)) for r in rows],
        )
        for tid, rows in by_test.items()
    ]