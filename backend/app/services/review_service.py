
from datetime import datetime, timezone


def record_review(
    db,
    entity_type,
    entity_id,
    action,
    reviewer_id,
    previous_data,
    updated_data,
    reviewer_comment
):

    from app.models.review_history import ReviewHistory

    history = ReviewHistory(

        entity_type=entity_type,

        entity_id=entity_id,

        action=action,

        previous_data=previous_data,

        updated_data=updated_data,

        reviewer_id=reviewer_id,

        reviewer_comment=reviewer_comment,

        reviewed_at=datetime.now(timezone.utc).replace(tzinfo=None)

    )

    db.add(history)
