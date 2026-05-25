from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.roles import router as roles_router
from app.api.v1.bases import router as bases_router
from app.api.v1.greenhouses import router as greenhouses_router
from app.api.v1.zones import router as zones_router
from app.api.v1.locations import router as locations_router
from app.api.v1.flower_varieties import router as flower_varieties_router
from app.api.v1.flower_batches import router as flower_batches_router
from app.api.v1.staff import router as staff_router
from app.api.v1.inbound import router as inbound_router
from app.api.v1.outbound import router as outbound_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.logs import router as logs_router
from app.api.v1.approval import router as approval_router

router = APIRouter()

router.include_router(auth_router)
router.include_router(users_router)
router.include_router(roles_router)
router.include_router(bases_router)
router.include_router(greenhouses_router)
router.include_router(zones_router)
router.include_router(locations_router)
router.include_router(flower_varieties_router)
router.include_router(flower_batches_router)
router.include_router(staff_router)
router.include_router(inbound_router)
router.include_router(outbound_router)
router.include_router(inventory_router)
router.include_router(logs_router)
router.include_router(approval_router)
