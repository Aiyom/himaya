from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.core.responses import api_response
from app.modules.policy.schemas import PolicyGenerateRequest
from app.modules.policy.service import generate_policy

router = APIRouter(prefix="/api/v1/policy", tags=["policy"])


@router.post("/generate")
async def generate(request: PolicyGenerateRequest, current_user: dict = Depends(get_current_user)):
    return api_response(data=generate_policy(request.policy_type, request.company_name, request.sector, request.data_categories))
