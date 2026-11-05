
import azure.functions as func
import json
import os
import uuid
from repository import movies

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)




def response(data, status=200):
    return func.HttpResponse(
        json.dumps(data),
        status_code=status,
        mimetype="application/json"
    )



def authenticated(req):
    expected = os.environ.get("MOVIE_API_KEY")
    supplied = req.headers.get("X-API-Key")
    return bool(expected) and supplied == expected


@app.route(route="movies", methods=["GET", "POST"])
def movies_collection(req: func.HttpRequest) -> func.HttpResponse:
    if not authenticated(req):
        return response({"error": "Unauthorized"}, 401)

    if req.method == "GET":
        return response(list(movies.values()))

    try:
        data = req.get_json()
    except ValueError:
        return response({"error": "Invalid JSON"}, 400)

    if not isinstance(data, dict):
        return response({"error": "JSON object required"}, 400)

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return response({"error": "Movie title is required"}, 400)

    year = data.get("year")
    if (not isinstance(year, int) or isinstance(year, bool)
            or year < 1888 or year > 2100):
        return response({"error": "Valid release year is required"}, 400)

    watched = data.get("watched", False)
    rating = data.get("rating")

    if not isinstance(watched, bool):
        return response({"error": "Watched must be true or false"}, 400)

    if rating is not None and (
        isinstance(rating, bool)
        or not isinstance(rating, (int, float))
        or not 1 <= rating <= 10
    ):
        return response({"error": "Rating must be between 1 and 10"}, 400)

    movie_id = str(uuid.uuid4())

    movie = {
        "id": movie_id,
        "title": title.strip(),
        "director": data.get("director", ""),
        "genre": data.get("genre", ""),
        "year": year,
        "watched": watched,
        "rating": rating
    }

    movies[movie_id] = movie
    return response(movie, 201)


@app.route(route="movies/{movie_id}", methods=["PUT", "DELETE"])
def movie_item(req: func.HttpRequest) -> func.HttpResponse:
    if not authenticated(req):
        return response({"error": "Unauthorized"}, 401)

    movie_id = req.route_params.get("movie_id")

    if movie_id not in movies:
        return response({"error": "Movie not found"}, 404)

    if req.method == "DELETE":
        deleted = movies.pop(movie_id)
        return response({
            "message": "Movie deleted",
            "movie": deleted
        })

    try:
        data = req.get_json()
    except ValueError:
        return response({"error": "Invalid JSON"}, 400)

    if not isinstance(data, dict):
        return response({"error": "JSON object required"}, 400)

    if "title" in data and (
        not isinstance(data["title"], str)
        or not data["title"].strip()
    ):
        return response({"error": "Movie title cannot be empty"}, 400)

    if "year" in data and (
        not isinstance(data["year"], int)
        or isinstance(data["year"], bool)
        or not 1888 <= data["year"] <= 2100
    ):
        return response({"error": "Invalid release year"}, 400)

    if "watched" in data and not isinstance(data["watched"], bool):
        return response({"error": "Watched must be true or false"}, 400)

    if "rating" in data and data["rating"] is not None and (
        isinstance(data["rating"], bool)
        or not isinstance(data["rating"], (int, float))
        or not 1 <= data["rating"] <= 10
    ):
        return response({"error": "Rating must be between 1 and 10"}, 400)

    for field in ["title", "director", "genre", "year", "watched", "rating"]:
        if field in data:
            movies[movie_id][field] = data[field]

    return response(movies[movie_id])
