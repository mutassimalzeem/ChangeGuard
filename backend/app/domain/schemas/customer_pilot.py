"""Version-one weekly feedback. Each unanswered time estimate remains unknown."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Rating = Literal["1", "2", "3", "4", "5", "not_observed"]
Experience = Literal["none", "once", "multiple", "not_observed"]
Intent = Literal["yes", "no", "unsure"]
Minutes = Annotated[int, Field(strict=True, ge=0, le=10080)]
Comment = Annotated[str, Field(max_length=1000)]


class WeeklySurvey(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    upload_ease: Rating
    processing_status_clarity: Rating
    extracted_field_trust: Rating
    evidence_link_trust: Rating
    risk_usefulness: Rating
    false_positives: Experience
    false_negatives: Experience
    review_minutes: Minutes | None
    saved_minutes: Minutes | None
    approval_experience: Rating
    missing_features: Comment
    blocking_issues: Comment
    weekly_use: Intent
    willingness_to_pay: Intent
    renewal_outcome: Comment
