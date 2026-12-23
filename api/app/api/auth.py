from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select
from app.db.session import get_session 
from app.models.models import Parent, Player, PlayerOwnership
from app.schemas.schemas import ParentLoginRequest, ParentLoginResponse
from app.schemas.schemas import ParentRegisterRequest, ParentRegisterResponse
from app.core.hashing_password import get_password_hash, verify_password
from app.core.create_token import create_access_token

router = APIRouter(prefix="/parent-auth", tags=["parent-auth"])

@router.post("/login", response_model=ParentLoginResponse)
def login_parent(data: ParentLoginRequest, session: Session = Depends(get_session)):
    parent = session.exec(select(Parent).where(Parent.email == data.email)).first()
    if not parent or not verify_password(data.password, parent.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    token = create_access_token({"sub": str(parent.id), "role": "parent"})
    return ParentLoginResponse(access_token=token, parent_id=parent.id)

@router.post("/register", response_model=ParentRegisterResponse)
def register_parent(data: ParentRegisterRequest, session: Session = Depends(get_session)):
    if session.exec(select(Parent).where(Parent.email == data.email)).first():
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")

    player = session.exec(select(Player).where(Player.invite_code == data.invite_code)).first()
    if not player:
        raise HTTPException(status_code=404, detail="Неверный инвайт-код")
    
    existing = session.exec(
        select(PlayerOwnership).where(
            PlayerOwnership.player_id == player.id,
            PlayerOwnership.status == "verified",
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Этот игрок уже привязан к другому аккаунту. Обратитесь к администратору.",
        )

    parent = Parent(
        email=data.email,
        password_hash=get_password_hash(data.password),
        full_name=data.full_name,
        phone=data.phone,
    )
    session.add(parent)
    session.flush()

    ownership = PlayerOwnership(
        parent_id=parent.id,
        player_id=player.id,
        status="verified",
        verification_method="invite_code",
        invite_code_used=data.invite_code,
    )
    session.add(ownership)
    session.commit()
    session.refresh(parent)

    token = create_access_token({"sub": str(parent.id), "role": "parent"})
    return ParentRegisterResponse(access_token=token, parent_id=parent.id)