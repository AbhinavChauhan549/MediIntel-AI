
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from langchain_core.messages import SystemMessage, HumanMessage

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
from app.core.llm import llm, LLMProvidersUnavailable


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/patients",
    tags=["Patients"]
)


def extract_llm_text(content):
    """
    Extract text from different LangChain provider response formats.
    Supports both string and list-based content.
    """

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []

        for block in content:
            if isinstance(block, str):
                text_parts.append(block)

            elif isinstance(block, dict) and block.get("text"):
                text_parts.append(block["text"])

        return "\n".join(text_parts)

    return str(content)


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

    result = compare_clinical_reports(
        db=db,
        patient_id=patient_id,
        owner_id=current_user.id,
        condition_name=condition.strip()
    )

    return result


# AI-GENERATED CLINICAL PROGRESS SUMMARY
@router.get("/{patient_id}/clinical-progress/summary")
def get_clinical_progress_summary(
    patient_id: int,
    condition: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 1. Verify patient ownership.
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

    # 2. Get the structured clinical comparison.
    comparison = compare_clinical_reports(
        db=db,
        patient_id=patient_id,
        owner_id=current_user.id,
        condition_name=condition.strip()
    )

    # 3. Check whether there is enough comparison data.
    comparisons = comparison.get("comparisons", [])

    if not comparisons:
        return {
            "patient_id": patient_id,
            "condition": condition,
            "comparison": comparison,
            "ai_summary": None,
            "message": (
                "There is insufficient approved clinical data "
                "to generate a progress summary."
            )
        }

    # 4. Prepare structured data for the LLM.
    comparison_json = json.dumps(
        comparison,
        indent=2,
        default=str
    )

    system_prompt = """
You are MediIntel AI, a healthcare document interpretation assistant.

Your task is to explain structured clinical report comparisons
in simple, patient-friendly language.

STRICT RULES:

1. Use only the information provided in the structured comparison.
2. Never invent laboratory values, reference ranges, symptoms,
   diagnoses, or medical history.
3. Do not independently diagnose any disease.
4. Do not prescribe medicines or recommend medication changes.
5. Do not interpret a numerical increase or decrease as automatically
   good or bad.
6. Respect the supplied trend_interpretation and clinical_status_change.
7. If reference ranges are missing, explicitly explain that the
   clinical significance cannot be reliably determined.
8. If units are incompatible or tests are ambiguous, do not interpret
   those comparisons.
9. Distinguish potentially favorable or unfavorable trends from
   confirmed clinical improvement or deterioration.
10. Suggest discussing concerning or unclear findings with a qualified
    healthcare professional.
11. Never claim that the patient has recovered or deteriorated based
    only on these laboratory comparisons.

Return the response with these sections:

## Overall Summary
A short explanation of the available comparison.

## Potentially Favorable Changes
Mention only changes explicitly categorized as potentially_favorable.

## Potentially Unfavorable Changes
Mention only changes explicitly categorized as potentially_unfavorable.

## Findings Requiring Attention
Mention persistent abnormalities, insufficient reference data,
ambiguous tests, unmatched tests, or other findings requiring context.

## Suggested Next Steps
Provide safe educational suggestions, such as reviewing results
with a healthcare professional and obtaining missing information.

If a section has no supported findings, explicitly say so.
Keep the explanation clear, neutral, and understandable.
"""

    human_prompt = f"""
Explain the following clinical report comparison.

Use the supplied structured data only.

CLINICAL COMPARISON DATA:

{comparison_json}
"""

    # 5. Generate the AI summary using shared Groq/Gemini fallback.
    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ])

        ai_summary = extract_llm_text(response.content)

    except LLMProvidersUnavailable:
        logger.exception(
            "Both LLM providers are unavailable during clinical summary generation."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI summary service is temporarily unavailable."
        )

    except Exception:
        logger.exception(
            "Clinical progress summary generation failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate clinical progress summary."
        )

    # 6. Return both calculated comparison and AI explanation.
    return {
        "patient_id": patient_id,
        "condition": condition.strip(),
        "comparison": comparison,
        "ai_summary": ai_summary
    }
