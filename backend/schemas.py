from pydantic import BaseModel, Field

class RoomControls(BaseModel):
    occupied: bool | None = None
    lux: float | None = Field(default=None, ge=0, le=2000)
    lights_on: bool | None = None

class TankControls(BaseModel):
    percent: float = Field(ge=0, le=100)
