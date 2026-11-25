"""Операции приложения, общие для JSON API и HTML-представлений."""

from datetime import datetime


from .models import Movie, Screening, Ticket
from .repository import CinemaRepository


def _movie_data(movie: Movie) -> dict[str, object]:
    return {
        "id": movie.id,
        "title": movie.title,
        "poster": movie.poster,
        "tag": movie.tag,
        "country": movie.country,
        "country_flag": movie.country_flag,
        "duration_minutes": movie.duration_minutes,
        "genres": list(movie.genres),
        "director": movie.director,
        "top_cast": list(movie.top_cast),
        "synopsis": movie.synopsis,
        "trailer_id": movie.trailer_id,
        "age_rating": movie.age_rating,
        "format": movie.format,
    }


def _screening_data(screening: Screening) -> dict[str, object]:
    return {
        "id": screening.id,
        "movie_id": screening.movie_id,
        "movie_title": screening.movie.title,
        "hall_id": screening.hall_id,
        "hall_name": screening.hall.name,
        "start": screening.start.isoformat(),
    }


def _ticket_data(ticket: Ticket) -> dict[str, object]:
    return {
        "id": ticket.id,
        "screening_id": ticket.screening_id,
        "seat_id": ticket.seat_id,
    }


class MovieQueryService:
    def __init__(self, repository: CinemaRepository):
        self.repository = repository

    def list_movies(
        self,
        *,
        title: str | None = None,
        country: str | None = None,
        age_rating: str | None = None,
    ) -> list[dict[str, object]]:
        movies = self.repository.list_movies(title=title, country=country, age_rating=age_rating)
        return [_movie_data(movie) for movie in movies]

    def get_details(
        self,
        movie_id: int,
        *,
        starts_from: datetime | None = None,
        starts_before: datetime | None = None,
    ) -> dict[str, object]:
        movie = self.repository.get_movie(movie_id)
        if movie is None:
            raise ValueError("Фильм не найден")

        screenings = self.list_screenings(
            movie_id=movie_id,
            starts_from=starts_from,
            starts_before=starts_before,
        )
        return {"movie": _movie_data(movie), "screenings": screenings}

    def list_screenings(
        self,
        *,
        movie_id: int | None = None,
        hall_id: int | None = None,
        starts_from: datetime | None = None,
        starts_before: datetime | None = None,
    ) -> list[dict[str, object]]:
        screenings = self.repository.list_screenings(
            movie_id=movie_id,
            hall_id=hall_id,
            starts_from=starts_from,
            starts_before=starts_before,
        )
        return [_screening_data(screening) for screening in screenings]

    def get_screening_details(self, screening_id: int) -> dict[str, object]:
        screening = self.repository.get_screening(screening_id)
        if screening is None:
            raise ValueError("Сеанс не найден")

        seats = self.repository.list_screening_seats(screening_id)
        return {
            "screening": _screening_data(screening),
            "seats": [
                {
                    "id": seat.id,
                    "hall_id": seat.hall_id,
                    "row": seat.row,
                    "number": seat.number,
                    "available": not seat.tickets,
                }
                for seat in seats
            ],
            "available_seats_count": sum(not seat.tickets for seat in seats),
        }


class BookingService:
    def __init__(self, repository: CinemaRepository):
        self.repository = repository

    def book_ticket(self, screening_id: int, seat_id: int) -> dict[str, object]:
        ticket = self.repository.book_ticket(screening_id, seat_id)
        return _ticket_data(ticket)

    def get_ticket(self, ticket_id: int) -> dict[str, object]:
        ticket = self.repository.get_ticket(ticket_id)
        if ticket is None:
            raise ValueError("Билет не найден")
        return _ticket_data(ticket)

    def list_tickets(self, *, screening_id: int | None = None) -> list[dict[str, object]]:
        tickets = self.repository.list_tickets(screening_id=screening_id)
        return [_ticket_data(ticket) for ticket in tickets]
