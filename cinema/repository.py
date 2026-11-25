from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager, joinedload

from .models import Hall, Movie, Screening, Seat, Ticket


class CinemaRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_movie(self, movie_id: int) -> Movie | None:
        return self.session.get(Movie, movie_id)

    def list_movies(
        self,
        *,
        title: str | None = None,
        country: str | None = None,
        age_rating: str | None = None,
    ) -> list[Movie]:
        statement = select(Movie)
        if title is not None:
            statement = statement.where(Movie.title.icontains(title, autoescape=True))
        if country is not None:
            statement = statement.where(Movie.country == country)
        if age_rating is not None:
            statement = statement.where(Movie.age_rating == age_rating)
        statement = statement.order_by(Movie.title, Movie.id)
        return self.session.scalars(statement).all()

    def get_hall(self, hall_id: int) -> Hall | None:
        return self.session.get(Hall, hall_id)

    def list_halls(self, *, name: str | None = None) -> list[Hall]:
        statement = select(Hall)
        if name is not None:
            statement = statement.where(Hall.name.icontains(name, autoescape=True))
        statement = statement.order_by(Hall.name)
        return self.session.scalars(statement).all()

    def get_seat(self, seat_id: int) -> Seat | None:
        return self.session.get(Seat, seat_id)

    def list_hall_seats(self, hall_id: int) -> list[Seat]:
        statement = select(Seat).where(Seat.hall_id == hall_id).order_by(Seat.row, Seat.number)
        return self.session.scalars(statement).all()

    def list_screening_seats(self, screening_id: int) -> list[Seat]:
        statement = (
            select(Seat)
            .join(Screening, Screening.hall_id == Seat.hall_id)
            .where(Screening.id == screening_id)
            .options(joinedload(Seat.tickets.and_(Ticket.screening_id == screening_id)))
            .order_by(Seat.row, Seat.number)
            .execution_options(populate_existing=True)
        )
        return self.session.scalars(statement).unique().all()

    def get_screening(self, screening_id: int) -> Screening | None:
        statement = (
            select(Screening)
            .where(Screening.id == screening_id)
            .options(joinedload(Screening.movie), joinedload(Screening.hall))
        )
        return self.session.scalar(statement)

    def list_screenings(
        self,
        *,
        movie_id: int | None = None,
        hall_id: int | None = None,
        starts_from: datetime | None = None,
        starts_before: datetime | None = None,
    ) -> list[Screening]:
        if starts_from is not None and starts_before is not None and starts_from > starts_before:
            raise ValueError("Начало интервала не может быть позже его конца")

        statement = (
            select(Screening)
            .join(Screening.hall)
            .options(joinedload(Screening.movie), contains_eager(Screening.hall))
        )
        if movie_id is not None:
            statement = statement.where(Screening.movie_id == movie_id)
        if hall_id is not None:
            statement = statement.where(Screening.hall_id == hall_id)
        if starts_from is not None:
            statement = statement.where(Screening.start >= starts_from)
        if starts_before is not None:
            statement = statement.where(Screening.start < starts_before)
        statement = statement.order_by(Screening.start, Hall.name)
        return self.session.scalars(statement).all()

    def get_ticket(self, ticket_id: int) -> Ticket | None:
        return self.session.get(Ticket, ticket_id)

    def list_tickets(
        self,
        *,
        screening_id: int | None = None,
    ) -> list[Ticket]:
        statement = select(Ticket)
        if screening_id is not None:
            statement = statement.where(Ticket.screening_id == screening_id)
        statement = statement.order_by(Ticket.id)
        return self.session.scalars(statement).all()

    def book_ticket(self, screening_id: int, seat_id: int) -> Ticket:
        """Create a booking; the caller is responsible for committing the transaction."""
        screening = self.get_screening(screening_id)
        if screening is None:
            raise ValueError("Сеанс не найден")

        seat = self.get_seat(seat_id)
        if seat is None:
            raise ValueError("Место не найдено")
        if seat.hall_id != screening.hall_id:
            raise ValueError("Место не принадлежит залу сеанса")

        statement = select(Ticket).where(
            Ticket.screening_id == screening_id,
            Ticket.seat_id == seat_id,
        )
        if self.session.scalar(statement) is not None:
            raise ValueError("Место уже забронировано на этот сеанс")

        ticket = Ticket(
            screening_id=screening_id,
            screening=screening,
            seat_id=seat_id,
            seat=seat,
        )
        self.session.add(ticket)
        self.session.commit()
        return ticket
