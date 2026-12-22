from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.menu import router as menu_router
from app.api.reservations import router as reservations_router
from app.api.restaurant import router as restaurant_router
from app.api.speech import router as speech_router
from app.api.voice import router as voice_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


app.include_router(health_router)
app.include_router(chat_router)
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(reservations_router)
app.include_router(speech_router)
app.include_router(voice_router)
