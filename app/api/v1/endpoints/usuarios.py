from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import func
from sqlmodel import Session, select

from app.api.v1.responses import (
    ADMIN_FORBIDDEN_RESPONSE,
    UNAUTHORIZED_RESPONSE,
    USUARIO_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from app.core.security import get_current_admin
from app.db.session import get_session
from app.models import PERFIL_ADMIN, PERFIL_FUNCIONARIO, User
from app.schemas.user import UserPerfilUpdate, UserRead

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get(
    "",
    response_model=list[UserRead],
    operation_id="usuarios_listar",
    summary="Listar usuários",
    description=(
        "Lista todas as contas cadastradas com nome, email e perfil. "
        "Rota exclusiva para administradores."
    ),
    response_description="Contas cadastradas, ordenadas por nome.",
    responses={
        401: UNAUTHORIZED_RESPONSE,
        403: ADMIN_FORBIDDEN_RESPONSE,
    },
)
def list_usuarios(
    session: Session = Depends(get_session),
    _admin: User = Depends(get_current_admin),
) -> list[User]:
    statement = select(User).order_by(func.lower(User.nome))
    return list(session.exec(statement).all())


@router.patch(
    "/{usuario_id}/perfil",
    response_model=UserRead,
    operation_id="usuarios_atualizar_perfil",
    summary="Alterar perfil de um usuário",
    description=(
        "Promove um funcionário a administrador ou rebaixa um "
        "administrador a funcionário. Rota exclusiva para administradores. "
        "O próprio administrador não pode alterar o próprio perfil e o "
        "sistema nunca fica sem ao menos um administrador."
    ),
    response_description="Usuário com o perfil atualizado.",
    responses={
        400: {
            "description": (
                "Alteração não permitida: perfil do próprio usuário ou "
                "remoção do último administrador."
            )
        },
        401: UNAUTHORIZED_RESPONSE,
        403: ADMIN_FORBIDDEN_RESPONSE,
        404: USUARIO_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def update_perfil(
    usuario_id: Annotated[int, Path(description="ID do usuário.")],
    perfil_in: UserPerfilUpdate,
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin),
) -> User:
    usuario = session.get(User, usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado.",
        )

    if admin.id == usuario.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Você não pode alterar o próprio perfil.",
        )

    if (
        usuario.perfil == PERFIL_ADMIN
        and perfil_in.perfil == PERFIL_FUNCIONARIO
    ):
        total_admins = session.exec(
            select(func.count()).select_from(User).where(
                User.perfil == PERFIL_ADMIN
            )
        ).one()
        if total_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "O sistema precisa de pelo menos um administrador."
                ),
            )

    usuario.perfil = perfil_in.perfil
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario
