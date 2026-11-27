from flask import Blueprint, abort, g, request
from flask.views import MethodView
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from .repository import CinemaRepository
from .schemas import (
    HallFilters,
    HallSchema,
    MovieFilters,
    MovieSchema,
    ScreeningFilters,
    ScreeningSchema,
    SeatSchema,
    TicketCreate,
    TicketFilters,
    TicketSchema,
)

api = Blueprint("api", __name__, url_prefix="/api")


@api.errorhandler(ValidationError)
def handle_validation_error(error):
    return {"errors": error.errors(include_context=False, include_input=False)}, 422


@api.errorhandler(HTTPException)
def handle_http_error(error):
    return {"error": error.description}, error.code


class RepositoryView(MethodView):
    def dispatch_request(self, **kwargs):
        self.repository = CinemaRepository(g.db_session)
        return super().dispatch_request(**kwargs)


class MovieListView(RepositoryView):
    def get(self):
        filters = MovieFilters.model_validate(request.args.to_dict())
        movies = self.repository.list_movies(**filters.model_dump())
        return [MovieSchema.model_validate(movie).model_dump(mode="json") for movie in movies]


class MovieDetailView(RepositoryView):
    def get(self, movie_id):
        movie = self.repository.get_movie(movie_id)
        if movie is None:
            abort(404, description="Фильм не найден")
        return MovieSchema.model_validate(movie).model_dump(mode="json")


class HallListView(RepositoryView):
    def get(self):
        filters = HallFilters.model_validate(request.args.to_dict())
        halls = self.repository.list_halls(**filters.model_dump())
        return [HallSchema.model_validate(hall).model_dump(mode="json") for hall in halls]


class HallDetailView(RepositoryView):
    def get(self, hall_id):
        hall = self.repository.get_hall(hall_id)
        if hall is None:
            abort(404, description="Зал не найден")
        return HallSchema.model_validate(hall).model_dump(mode="json")


class HallSeatListView(RepositoryView):
    def get(self, hall_id):
        if self.repository.get_hall(hall_id) is None:
            abort(404, description="Зал не найден")
        seats = self.repository.list_hall_seats(hall_id)
        return [SeatSchema.model_validate(seat).model_dump(mode="json") for seat in seats]


class SeatDetailView(RepositoryView):
    def get(self, seat_id):
        seat = self.repository.get_seat(seat_id)
        if seat is None:
            abort(404, description="Место не найдено")
        return SeatSchema.model_validate(seat).model_dump(mode="json")


class ScreeningListView(RepositoryView):
    def get(self):
        filters = ScreeningFilters.model_validate(request.args.to_dict())
        screenings = self.repository.list_screenings(**filters.model_dump())
        return [ScreeningSchema.model_validate(screening).model_dump(mode="json") for screening in screenings]


class ScreeningDetailView(RepositoryView):
    def get(self, screening_id):
        screening = self.repository.get_screening(screening_id)
        if screening is None:
            abort(404, description="Сеанс не найден")
        return ScreeningSchema.model_validate(screening).model_dump(mode="json")


class ScreeningSeatListView(RepositoryView):
    def get(self, screening_id):
        if self.repository.get_screening(screening_id) is None:
            abort(404, description="Сеанс не найден")
        seats = self.repository.list_screening_seats(screening_id)
        return [SeatSchema.model_validate(seat).model_dump(mode="json") for seat in seats]


class TicketListView(RepositoryView):
    def get(self):
        filters = TicketFilters.model_validate(request.args.to_dict())
        tickets = self.repository.list_tickets(**filters.model_dump())
        return [TicketSchema.model_validate(ticket).model_dump(mode="json") for ticket in tickets]

    def post(self):
        data = TicketCreate.model_validate(request.get_json())
        screening = self.repository.get_screening(data.screening_id)
        if screening is None:
            abort(404, description="Сеанс не найден")
        seat = self.repository.get_seat(data.seat_id)
        if seat is None:
            abort(404, description="Место не найдено")
        if seat.hall_id != screening.hall_id:
            abort(422, description="Место не принадлежит залу сеанса")
        try:
            ticket = self.repository.book_ticket(**data.model_dump())
        except ValueError as error:
            abort(409, description=str(error))
        return TicketSchema.model_validate(ticket).model_dump(mode="json"), 201


class TicketDetailView(RepositoryView):
    def get(self, ticket_id):
        ticket = self.repository.get_ticket(ticket_id)
        if ticket is None:
            abort(404, description="Билет не найден")
        return TicketSchema.model_validate(ticket).model_dump(mode="json")


api.add_url_rule("/movies", view_func=MovieListView.as_view("movies"))
api.add_url_rule("/movies/<int:movie_id>", view_func=MovieDetailView.as_view("movie"))
api.add_url_rule("/halls", view_func=HallListView.as_view("halls"))
api.add_url_rule("/halls/<int:hall_id>", view_func=HallDetailView.as_view("hall"))
api.add_url_rule("/halls/<int:hall_id>/seats", view_func=HallSeatListView.as_view("hall_seats"))
api.add_url_rule("/seats/<int:seat_id>", view_func=SeatDetailView.as_view("seat"))
api.add_url_rule("/screenings", view_func=ScreeningListView.as_view("screenings"))
api.add_url_rule("/screenings/<int:screening_id>", view_func=ScreeningDetailView.as_view("screening"))
api.add_url_rule("/screenings/<int:screening_id>/seats", view_func=ScreeningSeatListView.as_view("screening_seats"))
api.add_url_rule("/tickets", view_func=TicketListView.as_view("tickets"))
api.add_url_rule("/tickets/<int:ticket_id>", view_func=TicketDetailView.as_view("ticket"))
