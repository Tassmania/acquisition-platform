from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from acquisition.campaign import CampaignLoadError
from packages.domain import CompanyIdentifier
from services.assessment import (
    AssessmentApplicationService,
    DomainValidationError,
    TransitionError,
    build_assessment_service,
)

app: FastAPI


class AssessmentCreate(BaseModel):
    domain: str
    campaign: str
    registration_id: str | None = None


def create_app(service: AssessmentApplicationService | None = None) -> FastAPI:
    api = FastAPI()
    api.state.assessment_service = service

    def _service() -> AssessmentApplicationService:
        existing = api.state.assessment_service
        if existing is None:
            existing = build_assessment_service()
            api.state.assessment_service = existing
        return existing

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.post("/api/v1/assessments", status_code=201)
    def create_assessment(payload: AssessmentCreate) -> dict[str, str]:
        registration_id = (payload.registration_id or "").strip() or None
        identifiers = (
            (CompanyIdentifier(type="registration_id", value=registration_id),)
            if registration_id
            else None
        )
        try:
            service = _service()
            result = service.assess_company(
                payload.domain,
                payload.campaign,
                identifiers=identifiers,
            )
            advanced = service.request_next_step(result.assessment_id)
        except DomainValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except CampaignLoadError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {
            "assessment_id": result.assessment_id,
            "lifecycle_state": advanced.lifecycle_state,
            "company_id": result.company_id,
        }

    return api


app = create_app()
