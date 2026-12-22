from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user

from app.models.user import User
from app.models.patient import Patient

from app.schemas.patient import (
    PatientCreate,
    PatientUpdate,
    PatientResponse
)
from app.services.clinical_comparison import compare_clinical_reports

router = APIRouter(
    prefix="/api/patients",
    tags=["Patients"]
)


# CREATE PATIENT
@router.post(
    "/",
    response_model=PatientResponse,
    status_code=status.HTTP_201_CREATED
)
def create_patient(
    patient_data: PatientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    patient_code = patient_data.patient_code.strip()
    full_name = patient_data.full_name.strip()

    if not patient_code or not full_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patient code and full name cannot be empty."
        )

    existing_patient = db.scalar(
        select(Patient).where(
            Patient.owner_id == current_user.id,
            Patient.patient_code == patient_code
        )
    )

    if existing_patient:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Patient code already exists."
        )

    new_patient = Patient(
        patient_code=patient_code,
        full_name=full_name,
        date_of_birth=patient_data.date_of_birth,
        sex=patient_data.sex,
        owner_id=current_user.id
    )

    try:
        db.add(new_patient)
        db.commit()
        db.refresh(new_patient)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create patient. Patient code may already exist."
        )

    return new_patient


# GET ALL PATIENTS BELONGING TO CURRENT USER
@router.get(
    "/",
    response_model=list[PatientResponse]
)
def get_patients(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    patients = db.scalars(
        select(Patient)
        .where(Patient.owner_id == current_user.id)
        .order_by(Patient.created_at.desc())
    ).all()

    return patients


# GET SINGLE PATIENT
@router.get(
    "/{patient_id}",
    response_model=PatientResponse
)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.owner_id == current_user.id
        )
    )

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found."
        )

    return patient


# UPDATE PATIENT
@router.put(
    "/{patient_id}",
    response_model=PatientResponse
)
def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.owner_id == current_user.id
        )
    )

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found."
        )

    update_data = patient_data.model_dump(exclude_unset=True)

    if "patient_code" in update_data:
        if update_data["patient_code"] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Patient code cannot be null."
            )

        update_data["patient_code"] = update_data["patient_code"].strip()

        if not update_data["patient_code"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Patient code cannot be empty."
            )

        duplicate_patient = db.scalar(
            select(Patient).where(
                Patient.owner_id == current_user.id,
                Patient.patient_code == update_data["patient_code"],
                Patient.id != patient_id
            )
        )

        if duplicate_patient:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Patient code already exists."
            )

    if "full_name" in update_data:
        if update_data["full_name"] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Patient name cannot be null."
            )

        update_data["full_name"] = update_data["full_name"].strip()

        if not update_data["full_name"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Patient name cannot be empty."
            )

    for field, value in update_data.items():
        setattr(patient, field, value)

    try:
        db.commit()
        db.refresh(patient)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update patient."
        )

    return patient


# COMPARE PATIENT'S CLINICAL REPORTS
@router.get("/{patient_id}/clinical-progress")
def get_clinical_progress(
    patient_id: int,
    condition: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify patient ownership.
    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.owner_id == current_user.id
        )
    )

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found."
        )

    if not condition.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Condition name cannot be empty."
        )

    # Run clinical report comparison.
    result = compare_clinical_reports(
        db=db,
        patient_id=patient_id,
        owner_id=current_user.id,
        condition_name=condition
    )

    return result
