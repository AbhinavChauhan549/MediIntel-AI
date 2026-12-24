from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import and_, delete, or_

from app.core.storage_paths import (
    BASE_DIR,
    STORAGE_DIR,
    resolve_stored_document_path,
    get_new_document_path,
)
from app.services.vector_store import delete_document_chunks
from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.clinical_mention import ClinicalMention
from app.models.clinical_observation import ClinicalObservation
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.patient import Patient
from app.models.review_history import ReviewHistory
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.schemas.document_page import DocumentPageResponse
from app.schemas.review import MentionReviewRequest, ObservationReviewRequest
from app.services.clinical_extractor import extract_lab_observations
from app.services.document_classifier import classify_document
from app.services.document_indexer import index_document
from app.services.document_processor import extract_document_pages
from app.services.layout_extractor import extract_sections
from app.services.mention_extractor import extract_mentions
from app.services.review_service import record_review

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


# Maximum file size: 10 MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# Allowed extensions
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp"
}


# Validate actual file signature
def detect_file_type(content: bytes):

    if content.startswith(b"%PDF-"):
        return ".pdf", "application/pdf"

    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"

    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"

    if (
        content.startswith(b"RIFF")
        and content[8:12] == b"WEBP"
    ):
        return ".webp", "image/webp"

    return None, None


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document(
    file: UploadFile = File(...),
    patient_id: int | None = Form(default=None),
    report_date: date = Form(...),
    condition_name: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_path: Path | None = None

    try:
        # Validate report metadata.
        condition_name = condition_name.strip()
        if not condition_name:
            raise HTTPException(
                status_code=400,
                detail="Medical condition is required.",
            )
        if len(condition_name) > 150:
            raise HTTPException(
                status_code=400,
                detail="Condition name cannot exceed 150 characters.",
            )
        if report_date > date.today():
            raise HTTPException(
                status_code=400,
                detail="Report date cannot be in the future.",
            )

        # Validate filename and extension.
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required.")

        original_filename = Path(file.filename.replace("\\", "/")).name
        extension = Path(original_filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file extension.",
            )

        # A supplied patient must belong to the authenticated user.
        if patient_id is not None:
            patient = db.scalar(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.owner_id == current_user.id,
                )
            )
            if patient is None:
                raise HTTPException(status_code=404, detail="Patient not found.")

        # Read at most 10 MB + 1 byte to enforce the limit.
        content = await file.read(MAX_FILE_SIZE + 1)
        if not content:
            raise HTTPException(status_code=400, detail="Empty files are not allowed.")
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size cannot exceed 10 MB.",
            )

        detected_extension, detected_mime = detect_file_type(content)
        if detected_extension is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid or unsupported file content.",
            )

        valid_extensions = {
            ".jpg": ".jpg",
            ".jpeg": ".jpg",
            ".pdf": ".pdf",
            ".png": ".png",
            ".webp": ".webp",
        }
        if valid_extensions[extension] != detected_extension:
            raise HTTPException(
                status_code=400,
                detail="File extension does not match its content.",
            )

        # Store files in the standard user-specific storage directory.
        unique_filename = f"{uuid4().hex}{detected_extension}"

        file_path, relative_path = get_new_document_path(
            user_id=current_user.id,
            filename=unique_filename,
        )

        file_path.write_bytes(content)

        new_document = Document(
            original_filename=original_filename,
            stored_path=relative_path,
            mime_type=detected_mime,
            file_size=len(content),
            status="uploaded",
            owner_id=current_user.id,
            patient_id=patient_id,
            report_date=report_date,
            condition_name=condition_name,
        )
        db.add(new_document)
        db.commit()
        db.refresh(new_document)
        return new_document

    except HTTPException:
        db.rollback()
        if file_path is not None and file_path.exists():
            file_path.unlink()
        raise
    except Exception:
        db.rollback()
        if file_path is not None and file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=500,
            detail="Document upload failed.",
        )
    finally:
        await file.close()


@router.get(
    "/",
    response_model=list[DocumentResponse]
)
def get_my_documents(

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    documents = db.scalars(
        select(Document)
        .where(Document.owner_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
    ).all()

    return documents


@router.post("/{document_id}/process")
def process_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id,
        )
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Do not reprocess an existing document: replacing its page rows can
    # invalidate observation/page links and destroy longitudinal auditability.
    existing_pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document.id)
        .order_by(DocumentPage.page_number)
    ).all()
    if existing_pages:
        raise HTTPException(
            status_code=409,
            detail=(
                "This document has already been processed. Upload a new document "
                "if you need to process a revised report; existing clinical history "
                "will be preserved."
            ),
        )

    # Resolve and validate the stored path, including approved legacy paths.
    try:
        file_path = resolve_stored_document_path(document.stored_path)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document storage path.",
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Original document file not found.",
        )

    document.status = "processing"
    db.commit()

    try:
        pages = extract_document_pages(file_path)
        if not pages:
            raise ValueError("No pages found in document.")

        for page_data in pages:
            db.add(
                DocumentPage(
                    document_id=document.id,
                    page_number=page_data["page_number"],
                    extracted_text=page_data["extracted_text"],
                    extraction_method=page_data["extraction_method"],
                )
            )

        document.status = "processed"
        db.commit()
        return {
            "message": "Document processed successfully.",
            "document_id": document.id,
            "total_pages": len(pages),
            "status": document.status,
        }

    except Exception as exc:
        db.rollback()
        failed_document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.owner_id == current_user.id,
            )
        )
        if failed_document is not None:
            failed_document.status = "failed"
            db.commit()
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(exc)}",
        )


@router.get(
    "/{document_id}/pages",
    response_model=list[DocumentPageResponse]
)
def get_document_pages(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()

    return pages


@router.post("/{document_id}/classify")
def classify_uploaded_document(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    # 1. Find document belonging to current user
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # 2. Retrieve extracted pages
    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()

    if not pages:

        raise HTTPException(
            status_code=400,
            detail="Please process the document before classification"
        )

    # 3. Combine page text for classification
    full_text = "\n".join(
        page.extracted_text
        for page in pages
    ).strip()

    if not full_text:

        raise HTTPException(
            status_code=422,
            detail="No readable text found in the document"
        )

    # 4. Classify document
    classification = classify_document(full_text)

    # 5. Extract sections page by page
    for page in pages:

        page.sections = extract_sections(
            page.extracted_text
        )

    # 6. Save classification result
    document.document_type = classification["document_type"]

    document.classification_confidence = classification["confidence"]

    document.classification_method = classification["method"]

    try:

        db.commit()

        db.refresh(document)

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save classification results"
        )

    # 7. Return result
    return {

        "message": "Document classified successfully",

        "document_id": document.id,

        "document_type": document.document_type,

        "confidence": document.classification_confidence,

        "classification_method": document.classification_method,

        "category_scores": classification["scores"],

        "total_pages": len(pages),

        "sections_extracted": sum(
            len(page.sections or {})
            for page in pages
        )

    }


@router.get("/{document_id}/sections")
def get_document_sections(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    # Verify document ownership
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Retrieve page-level sections
    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()

    return {

        "document_id": document.id,

        "document_type": document.document_type,

        "pages": [

            {
                "page_number": page.page_number,

                "sections": page.sections or {}

            }

            for page in pages

        ]

    }


@router.post("/{document_id}/extract-clinical-data")
def extract_clinical_data(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Step 1: Lock the document row to prevent concurrent extraction.
    document = db.scalar(
        select(Document)
        .where(
            Document.id == document_id,
            Document.owner_id == current_user.id,
        )
        .with_for_update()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    # Step 2: Check extraction status.
    if document.clinical_extraction_status == "completed":
        raise HTTPException(
            status_code=409,
            detail="Clinical extraction has already been completed.",
        )

    if document.clinical_extraction_status == "processing":
        raise HTTPException(
            status_code=409,
            detail="Clinical extraction is already in progress.",
        )

    # Step 3: Retrieve document pages.
    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()

    if not pages:
        raise HTTPException(
            status_code=400,
            detail="Process the document before clinical extraction.",
        )

    # Step 4: Protect previously extracted clinical data.
    existing_observation = db.scalar(
        select(ClinicalObservation.id)
        .where(ClinicalObservation.document_id == document_id)
        .limit(1)
    )

    existing_mention = db.scalar(
        select(ClinicalMention.id)
        .where(ClinicalMention.document_id == document_id)
        .limit(1)
    )

    if existing_observation is not None or existing_mention is not None:
        # Handle records created before extraction tracking was introduced.
        document.clinical_extraction_status = "completed"
        db.commit()

        raise HTTPException(
            status_code=409,
            detail=(
                "Clinical data already exists for this document. "
                "Existing observations and review history were preserved."
            ),
        )

    # Step 5: Mark extraction as processing.
    document.clinical_extraction_status = "processing"
    db.commit()

    observations = []
    mentions = []

    try:
        # Step 6: Extract clinical data from every page.
        for page in pages:
            page_text = page.extracted_text or ""

            lab_results = extract_lab_observations(page_text)
            clinical_mentions = extract_mentions(page_text)

            for item in lab_results:
                observation = ClinicalObservation(
                    document_id=document.id,
                    document_page_id=page.id,
                    test_name=item["test_name"],
                    value_text=item["value_text"],
                    numeric_value=item["numeric_value"],
                    unit=item["unit"],
                    reference_range=item["reference_range"],
                    source_text=item["source_text"],
                    extraction_method=item["extraction_method"],
                    confidence=item["confidence"],
                    review_status="pending",
                )

                db.add(observation)
                observations.append(item)

            for item in clinical_mentions:
                mention = ClinicalMention(
                    document_id=document.id,
                    document_page_id=page.id,
                    entity_type=item["entity_type"],
                    entity_text=item["entity_text"],
                    context=item["context"],
                    extraction_method=item["extraction_method"],
                    confidence=item["confidence"],
                    review_status="pending",
                )

                db.add(mention)
                mentions.append(item)

        # Step 7: Mark extraction as completed.
        # This also happens when zero observations and mentions are found.
        document.clinical_extraction_status = "completed"

        db.commit()

    except Exception:
        db.rollback()

        # Mark extraction as failed so that it can be retried.
        try:
            failed_document = db.scalar(
                select(Document)
                .where(
                    Document.id == document_id,
                    Document.owner_id == current_user.id,
                )
                .with_for_update()
            )

            if failed_document is not None:
                failed_document.clinical_extraction_status = "failed"
                db.commit()

        except Exception:
            db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Clinical extraction failed.",
        )

    return {
        "message": "Clinical extraction completed.",
        "document_id": document.id,
        "clinical_extraction_status": "completed",
        "total_pages": len(pages),
        "observations_extracted": len(observations),
        "mentions_extracted": len(mentions),
        "review_status": "pending",
    }

@router.get("/{document_id}/observations")
def get_clinical_observations(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    results = db.scalars(
        select(ClinicalObservation)
        .where(
            ClinicalObservation.document_id == document_id
        )
        .order_by(ClinicalObservation.id)
    ).all()

    return results


@router.get("/{document_id}/mentions")
def get_clinical_mentions(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    results = db.scalars(
        select(ClinicalMention)
        .where(
            ClinicalMention.document_id == document_id
        )
        .order_by(ClinicalMention.id)
    ).all()

    return results


@router.get("/{document_id}/pending-observations")
def get_pending_observations(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    observations = db.scalars(
        select(ClinicalObservation)
        .where(
            ClinicalObservation.document_id == document_id,
            ClinicalObservation.review_status == "pending"
        )
        .order_by(ClinicalObservation.id)
    ).all()

    return observations


@router.put("/observations/{observation_id}/review")
def review_observation(
    observation_id: int,
    review_data: ObservationReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    observation = db.scalar(
        select(ClinicalObservation)
        .join(
            Document,
            ClinicalObservation.document_id == Document.id
        )
        .where(
            ClinicalObservation.id == observation_id,
            Document.owner_id == current_user.id
        )
    )

    if observation is None:
        raise HTTPException(
            status_code=404,
            detail="Observation not found"
        )

    if observation.review_status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Observation has already been reviewed"
        )

    action = review_data.action

    previous_data = {
        "test_name": observation.test_name,
        "value_text": observation.value_text,
        "numeric_value": observation.numeric_value,
        "unit": observation.unit,
        "reference_range": observation.reference_range
    }

    if action == "edit":
        # Schema validation requires both fields and a numeric value.
        observation.test_name = review_data.test_name
        observation.value_text = review_data.value_text
        observation.numeric_value = float(review_data.value_text)

        observation.unit = review_data.unit
        observation.reference_range = review_data.reference_range

    updated_data = {
        "test_name": observation.test_name,
        "value_text": observation.value_text,
        "numeric_value": observation.numeric_value,
        "unit": observation.unit,
        "reference_range": observation.reference_range
    }

    observation.review_status = (
        "approved" if action in ["approve", "edit"]
        else "rejected"
    )

    observation.reviewed_by = current_user.id
    observation.reviewed_at = datetime.now(timezone.utc).replace(
        tzinfo=None
    )
    observation.reviewer_comment = review_data.reviewer_comment

    try:
        record_review(
            db=db,
            entity_type="clinical_observation",
            entity_id=observation.id,
            action=action,
            reviewer_id=current_user.id,
            previous_data=previous_data,
            updated_data=updated_data,
            reviewer_comment=review_data.reviewer_comment
        )

        db.commit()
        db.refresh(observation)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save review"
        )

    return {
        "message": "Observation review completed",
        "observation_id": observation.id,
        "action": action,
        "review_status": observation.review_status
    }


@router.get("/{document_id}/pending-mentions")
def get_pending_mentions(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    mentions = db.scalars(
        select(ClinicalMention)
        .where(
            ClinicalMention.document_id == document_id,
            ClinicalMention.review_status == "pending"
        )
        .order_by(ClinicalMention.id)
    ).all()

    return mentions


@router.put("/mentions/{mention_id}/review")
def review_mention(

    mention_id: int,

    review_data: MentionReviewRequest,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    mention = db.scalar(
        select(ClinicalMention)
        .join(
            Document,
            ClinicalMention.document_id == Document.id
        )
        .where(
            ClinicalMention.id == mention_id,
            Document.owner_id == current_user.id
        )
    )

    if mention is None:

        raise HTTPException(
            status_code=404,
            detail="Clinical mention not found"
        )

    if mention.review_status != "pending":

        raise HTTPException(
            status_code=409,
            detail="Mention has already been reviewed"
        )

    action = review_data.action

    previous_data = {
        "entity_type": mention.entity_type,
        "entity_text": mention.entity_text,
        "context": mention.context
    }

    if action == "edit":

        if not review_data.entity_text:

            raise HTTPException(
                status_code=422,
                detail="entity_text is required for editing"
            )

        if not review_data.entity_type:

            raise HTTPException(
                status_code=422,
                detail="entity_type is required for editing"
            )

        mention.entity_text = review_data.entity_text.strip()

        mention.entity_type = review_data.entity_type

        if review_data.context is not None:
            mention.context = review_data.context

    updated_data = {
        "entity_type": mention.entity_type,
        "entity_text": mention.entity_text,
        "context": mention.context
    }

    mention.review_status = (
        "approved" if action in ["approve", "edit"]
        else "rejected"
    )

    mention.reviewed_by = current_user.id

    mention.reviewed_at = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    mention.reviewer_comment = review_data.reviewer_comment

    try:

        record_review(
            db=db,
            entity_type="clinical_mention",
            entity_id=mention.id,
            action=action,
            reviewer_id=current_user.id,
            previous_data=previous_data,
            updated_data=updated_data,
            reviewer_comment=review_data.reviewer_comment
        )

        db.commit()

        db.refresh(mention)

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save mention review"
        )

    return {
        "message": "Clinical mention review completed",
        "mention_id": mention.id,
        "action": action,
        "review_status": mention.review_status
    }


@router.get("/{document_id}/review-history")
def get_review_history(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    observation_ids = select(
        ClinicalObservation.id
    ).where(
        ClinicalObservation.document_id == document_id
    )

    mention_ids = select(
        ClinicalMention.id
    ).where(
        ClinicalMention.document_id == document_id
    )

    history = db.scalars(
        select(ReviewHistory)
        .where(
            (
                (ReviewHistory.entity_type == "clinical_observation")
                & ReviewHistory.entity_id.in_(observation_ids)
            )
            |
            (
                (ReviewHistory.entity_type == "clinical_mention")
                & ReviewHistory.entity_id.in_(mention_ids)
            )
        )
        .order_by(ReviewHistory.reviewed_at.desc())
    ).all()

    return history


@router.get("/{document_id}/approved-observations")
def get_approved_observations(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    observations = db.scalars(
        select(ClinicalObservation)
        .where(
            ClinicalObservation.document_id == document_id,
            ClinicalObservation.review_status == "approved"
        )
        .order_by(ClinicalObservation.id)
    ).all()

    return observations


@router.get("/{document_id}/file")
def view_document_file(

    document_id: int,

    current_user: User = Depends(get_current_user),

    db: Session = Depends(get_db)

):

    # Verify document ownership
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Resolve and validate the original file path.
    try:
        file_path = resolve_stored_document_path(document.stored_path)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document storage path."
        )

    if not file_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Original document file not found"
        )

    # Return the file only to its authorized owner
    return FileResponse(
        path=file_path,
        media_type=document.mime_type
    )


@router.post("/{document_id}/index")
def index_uploaded_document(
    document_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Verify document ownership
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    try:
        result = index_document(
            db=db,
            document_id=document_id
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Document indexing failed."
        )


@router.delete("/{document_id}")
def delete_uploaded_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Verify document ownership.
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # 2. Resolve and securely validate the stored file path.
    # The file itself does not need to exist for database deletion.
    try:
        file_path = resolve_stored_document_path(document.stored_path)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document storage path"
        )

    # 3. Collect related clinical record IDs.
    observation_ids = db.scalars(
        select(ClinicalObservation.id).where(
            ClinicalObservation.document_id == document_id
        )
    ).all()

    mention_ids = db.scalars(
        select(ClinicalMention.id).where(
            ClinicalMention.document_id == document_id
        )
    ).all()

    # 4. Remove ChromaDB chunks first.
    try:
        delete_document_chunks(document_id)

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to remove document search index. Please retry."
        )

    # 5. Delete related database records.
    try:
        if observation_ids:
            db.execute(
                delete(ReviewHistory).where(
                    and_(
                        ReviewHistory.entity_type == "clinical_observation",
                        ReviewHistory.entity_id.in_(observation_ids)
                    )
                )
            )

        if mention_ids:
            db.execute(
                delete(ReviewHistory).where(
                    and_(
                        ReviewHistory.entity_type == "clinical_mention",
                        ReviewHistory.entity_id.in_(mention_ids)
                    )
                )
            )

        db.execute(
            delete(ClinicalObservation).where(
                ClinicalObservation.document_id == document_id
            )
        )

        db.execute(
            delete(ClinicalMention).where(
                ClinicalMention.document_id == document_id
            )
        )

        # Delete document and associated page records.
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document database records"
        )

    # 6. Remove physical file after database commit.
    # Missing files are skipped; database deletion remains successful.
    file_cleanup_warning = None

    try:
        if file_path.is_file():
            file_path.unlink()

    except OSError:
        file_cleanup_warning = (
            "Database and search index were deleted, "
            "but the stored file could not be removed."
        )

    return {
        "message": "Document deleted successfully",
        "document_id": document_id,
        "file_cleanup_warning": file_cleanup_warning
    }