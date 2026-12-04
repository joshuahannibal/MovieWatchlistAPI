
import os
from functools import lru_cache

from azure.data.tables import TableClient, UpdateMode
from azure.core.exceptions import (
    ResourceNotFoundError,
    ResourceExistsError
)
from azure.identity import ManagedIdentityCredential

PARTITION_KEY = "movies"


@lru_cache(maxsize=1)
def get_table():
    table_name = os.getenv("MOVIE_TABLE_NAME", "Movies")
    connection = os.getenv("MOVIE_STORAGE_CONNECTION")

    # Local development using Azurite
    if connection:
        table = TableClient.from_connection_string(
            conn_str=connection,
            table_name=table_name
        )

        try:
            table.create_table()
        except ResourceExistsError:
            pass

        return table

    # Azure deployment using Managed Identity
    credential = ManagedIdentityCredential(
        client_id=os.environ["AzureWebJobsStorage__clientId"]
    )

    return TableClient(
        endpoint=os.environ["MOVIE_TABLE_ENDPOINT"],
        table_name=table_name,
        credential=credential
    )


def to_movie(entity):
    return {
        "id": entity["RowKey"],
        "title": entity["title"],
        "director": entity.get("director", ""),
        "genre": entity.get("genre", ""),
        "year": entity.get("year"),
        "watched": entity.get("watched", False),
        "rating": entity.get("rating"),
        "isClassic": entity.get("isClassic", False)
    }


def to_entity(movie):
    entity = {
        "PartitionKey": PARTITION_KEY,
        "RowKey": movie["id"],
        "title": movie["title"],
        "director": movie.get("director", ""),
        "genre": movie.get("genre", ""),
        "year": movie.get("year"),
        "watched": movie.get("watched", False),
        "rating": movie.get("rating"),
        "isClassic": movie.get("isClassic", False)
    }

    return {
        key: value
        for key, value in entity.items()
        if value is not None
    }


def create_movie(movie):
    get_table().create_entity(
        entity=to_entity(movie)
    )
    return movie


def list_movies():
    entities = get_table().query_entities(
        query_filter="PartitionKey eq 'movies'"
    )

    return [to_movie(entity) for entity in entities]


def get_movie(movie_id):
    try:
        entity = get_table().get_entity(
            partition_key=PARTITION_KEY,
            row_key=movie_id
        )
        return to_movie(entity)
    except ResourceNotFoundError:
        return None


def update_movie(movie):
    get_table().update_entity(
        entity=to_entity(movie),
        mode=UpdateMode.REPLACE
    )
    return movie


def delete_movie(movie_id):
    movie = get_movie(movie_id)

    if movie is None:
        return None

    get_table().delete_entity(
        partition_key=PARTITION_KEY,
        row_key=movie_id
    )

    return movie


def validate_movies():
    updated_count = 0

    for movie in list_movies():
        year = movie.get("year")

        # Movies released before 2000 are classics
        should_be_classic = year is not None and year < 2000

        # Only update records that need to change
        if movie.get("isClassic", False) != should_be_classic:
            movie["isClassic"] = should_be_classic
            update_movie(movie)
            updated_count += 1

    return updated_count
