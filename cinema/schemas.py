from datetime import datetime

from pydantic import BaseModel, ConfigDict, PositiveInt, model_validator


class MovieFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    country: str | None = None
    age_rating: str | None = None


class HallFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None


class ScreeningFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    movie_id: PositiveInt | None = None
    hall_id: PositiveInt | None = None
    starts_from: datetime | None = None
    starts_before: datetime | None = None

    @model_validator(mode="after")
    def validate_interval(self):
        if self.starts_from is not None and self.starts_before is not None:
            try:
                invalid = self.starts_from > self.starts_before
            except TypeError:
                raise ValueError("Даты должны использовать одинаковый формат часового пояса") from None
            if invalid:
                raise ValueError("Начало интервала не может быть позже его конца")
        return self


class TicketFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    screening_id: PositiveInt | None = None


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    screening_id: PositiveInt
    seat_id: PositiveInt


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MovieSchema(ORMModel):
    id: int
    title: str
    poster: str
    tag: str | None
    country: str
    country_flag: str
    duration_minutes: int
    genres: list[str]
    director: str
    top_cast: list[str]
    synopsis: str
    trailer_id: str
    age_rating: str
    format: str


class HallSchema(ORMModel):
    id: int
    name: str
    description: str
    image: str


class SeatSchema(ORMModel):
    id: int
    row: int
    number: int
    hall_id: int


class ScreeningSchema(ORMModel):
    id: int
    movie_id: int
    hall_id: int
    start: datetime


class TicketSchema(ORMModel):
    id: int
    screening_id: int
    seat_id: int
