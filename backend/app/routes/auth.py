
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user

from app.models.user import User
from app.models.document import Document
from app.models.clinical_observation import ClinicalObservation
from app.models.clinical_mention import ClinicalMention
from app.models.review_history import ReviewHistory

from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    AccountDeleteRequest
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)

from app.services.vector_store import delete_document_chunks


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage" / "documents"


# USER REGISTRATION
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    email = str(user_data.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=email,
        hashed_password=hash_password(user_data.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    return new_user


# USER LOGIN
@router.post(
    "/login",
    response_model=TokenResponse
)
def login_user(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    email = str(login_data.email).strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or not verify_password(
        login_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive"
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# GET CURRENT USER
@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# DELETE USER ACCOUNT
@router.delete("/account")
def delete_account(
    request: AccountDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Verify current password
    if not verify_password(
        request.password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password"
        )

    # 2. Find all documents owned by this user
    documents = db.scalars(
        select(Document).where(
            Document.owner_id == current_user.id
        )
    ).all()

    document_ids = [doc.id for doc in documents]

    # 3. Validate uploaded file paths before deleting anything
    storage_root = STORAGE_DIR.resolve()
    file_paths = []

    for document in documents:
        if document.stored_path:
            file_path = Path(document.stored_path).resolve()

            if not file_path.is_relative_to(storage_root):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsafe document storage path detected"
                )

            file_paths.append(file_path)

    # 4. Collect clinical observation and mention IDs
    observation_ids = []
    mention_ids = []

    if document_ids:
        observation_ids = db.scalars(
            select(ClinicalObservation.id).where(
                ClinicalObservation.document_id.in_(document_ids)
            )
        ).all()

        mention_ids = db.scalars(
            select(ClinicalMention.id).where(
                ClinicalMention.document_id.in_(document_ids)
            )
        ).all()

    # 5. Remove document vectors from ChromaDB
    try:
        for document_id in document_ids:
            delete_document_chunks(document_id)

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not clean document vectors. Account deletion was not completed."
        )

    # 6. Delete review history associated with this user
    #    Includes records where this user was the reviewer.
    history_conditions = [
        ReviewHistory.reviewer_id == current_user.id
    ]

    if observation_ids:
        history_conditions.append(
            (
                (ReviewHistory.entity_type == "clinical_observation") &
                (ReviewHistory.entity_id.in_(observation_ids))
            )
        )

    if mention_ids:
        history_conditions.append(
            (
                (ReviewHistory.entity_type == "clinical_mention") &
                (ReviewHistory.entity_id.in_(mention_ids))
            )
        )

    try:
        db.execute(
            delete(ReviewHistory).where(
                or_(*history_conditions)
            )
        )

        # 7. Delete clinical records
        if document_ids:
            db.execute(
                delete(ClinicalObservation).where(
                    ClinicalObservation.document_id.in_(document_ids)
                )
            )

            db.execute(
                delete(ClinicalMention).where(
                    ClinicalMention.document_id.in_(document_ids)
                )
            )

        # 8. Delete the user.
        # SQLAlchemy relationships and database foreign-key
        # cascades handle related documents, patients,
        # research conversations, chat conversations and messages.
        db.delete(current_user)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Account deletion failed. Please try again."
        )

    # 9. Delete physical document files after database commit
    file_cleanup_warning = False

    for file_path in file_paths:
        try:
            if file_path.exists():
                file_path.unlink()
        except OSError:
            file_cleanup_warning = True

    return {
        "message": "Your account and associated database records have been deleted.",
        "file_cleanup_warning": file_cleanup_warning
    }
