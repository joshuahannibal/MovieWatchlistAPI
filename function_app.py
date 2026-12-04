
import azure.functions as func
import json
import os
import uuid
import logging
import hmac
from azure.monitor.opentelemetry import configure_azure_monitor

from datetime import datetime, timezone

from azure.core.exceptions import AzureError, ResourceNotFoundError

from repository import (
    create_movie,
    list_movies,
    get_movie,
    update_movie,
    delete_movie,
    validate_movies
)

from functools import lru_cache
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

# Configure Application Insights telemetry in Azure
telemetry_logger = logging.getLogger("movie_watchlist.telemetry")
telemetry_logger.setLevel(logging.INFO)

if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    configure_azure_monitor(
        logger_name="movie_watchlist.telemetry",
        instrumentation_options={
            "azure_sdk": {"enabled": True},
            "requests": {"enabled": True}
        }
    )

app = func.FunctionApp(
    http_auth_level=func.AuthLevel.ANONYMOUS
)


def response(data, status=200):
    return func.HttpResponse(
        json.dumps(data),
        status_code=status,
        mimetype="application/json"
    )



@lru_cache(maxsize=1)
def get_secret_client():
    credential = DefaultAzureCredential(
        managed_identity_client_id=os.environ[
            "AzureWebJobsStorage__clientId"
        ]
    )

    return SecretClient(
        vault_url=os.environ["KEY_VAULT_URL"],
        credential=credential
    )


def get_api_key():
    # Local development
    if os.getenv("MOVIE_STORAGE_CONNECTION") == "UseDevelopmentStorage=true":
        return os.getenv("MOVIE_API_KEY")

    # Azure deployment
    secret_name = os.environ["KEY_VAULT_SECRET_NAME"]
    secret = get_secret_client().get_secret(secret_name)

    return secret.value


def authorized(req):
    supplied_key = req.headers.get("X-API-Key", "")

    if not supplied_key:
        return False

    try:
        expected_key = get_api_key()

        return bool(expected_key) and hmac.compare_digest(
            supplied_key.encode("utf-8"),
            expected_key.encode("utf-8")
        )

    except (AzureError, KeyError):
        logging.exception("API key retrieval failed")
        return False



def validate_data(data, creating=False):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"

    if creating and "title" not in data:
        return "Movie title is required"

    if "title" in data:
        if (
            not isinstance(data["title"], str)
            or not data["title"].strip()
        ):
            return "Movie title cannot be empty"

    for field in ["director", "genre"]:
        if field in data and not isinstance(data[field], str):
            return f"{field} must be a string"

    if "year" in data:
        if (
            not isinstance(data["year"], int)
            or isinstance(data["year"], bool)
            or not 1888 <= data["year"] <= 2100
        ):
            return "Invalid release year"

    if "watched" in data:
        if not isinstance(data["watched"], bool):
            return "Watched must be true or false"

    if "rating" in data and data["rating"] is not None:
        if (
            isinstance(data["rating"], bool)
            or not isinstance(data["rating"], (int, float))
            or not 1 <= data["rating"] <= 10
        ):
            return "Rating must be between 1 and 10"

    return None


@app.route(route="movies", methods=["GET", "POST"])
def movies_collection(req: func.HttpRequest) -> func.HttpResponse:

    if not authorized(req):
        logging.warning("Unauthorized movie collection request")
        return response({"error": "Unauthorized"}, 401)

    try:
        if req.method == "GET":
            movies = list_movies()
            logging.info("Retrieved %s movies", len(movies))
            return response(movies, 200)

        try:
            data = req.get_json()
        except ValueError:
            return response({"error": "Invalid JSON"}, 400)

        error = validate_data(data, creating=True)

        if error:
            return response({"error": error}, 400)

        movie = {
            "id": str(uuid.uuid4()),
            "title": data["title"].strip(),
            "director": data.get("director", ""),
            "genre": data.get("genre", ""),
            "year": data.get("year"),
            "watched": data.get("watched", False),
            "rating": data.get("rating"),
            "isClassic": False
        }

        create_movie(movie)

        logging.info("Movie created: %s", movie["id"])

        return response(movie, 201)

    except AzureError:
        logging.exception("Movie collection storage operation failed")
        return response({"error": "Storage operation failed"}, 500)


@app.route(
    route="movies/{movie_id}",
    methods=["PUT", "DELETE"]
)
def movie_item(req: func.HttpRequest) -> func.HttpResponse:

    if not authorized(req):
        logging.warning("Unauthorized movie item request")
        return response({"error": "Unauthorized"}, 401)

    movie_id = req.route_params.get("movie_id")

    try:
        uuid.UUID(movie_id)
    except (ValueError, TypeError, AttributeError):
        return response({"error": "Movie not found"}, 404)

    try:
        if req.method == "DELETE":
            movie = delete_movie(movie_id)

            if movie is None:
                return response({"error": "Movie not found"}, 404)

            logging.info("Movie deleted: %s", movie_id)

            return response({
                "message": "Movie deleted",
                "movie": movie
            }, 200)

        movie = get_movie(movie_id)

        if movie is None:
            return response({"error": "Movie not found"}, 404)

        try:
            data = req.get_json()
        except ValueError:
            return response({"error": "Invalid JSON"}, 400)

        error = validate_data(data)

        if error:
            return response({"error": error}, 400)

        for field in [
            "title",
            "director",
            "genre",
            "year",
            "watched",
            "rating"
        ]:
            if field in data:
                movie[field] = data[field]

        update_movie(movie)

        logging.info("Movie updated: %s", movie_id)

        return response(movie, 200)

    except ResourceNotFoundError:
        return response({"error": "Movie not found"}, 404)

    except AzureError:
        logging.exception("Movie item storage operation failed")
        return response({"error": "Storage operation failed"}, 500)


@app.route(
    route="movies/validate",
    methods=["PATCH"]
)
def movies_validate(req: func.HttpRequest) -> func.HttpResponse:

    if not authorized(req):
        logging.warning("Unauthorized batch validation request")
        return response({"error": "Unauthorized"}, 401)

    try:
        updated_count = validate_movies()

        timestamp = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ).replace("+00:00", "Z")

        logging.info(
            "Batch validation completed. Updated %s movies",
            updated_count
        )


        telemetry_logger.info(
            "ValidationTriggered",
            extra={
                "microsoft.custom_event.name": "ValidationTriggered",
                "updatedCount": updated_count,
                "validationTimestamp": timestamp,
                "status": "Success"
            }
        )


        return response({
            "updatedCount": updated_count,
            "timestamp": timestamp
        }, 200)

    except AzureError:
        logging.exception("Batch validation failed")
        return response({
            "error": "Batch validation failed"
        }, 500)
