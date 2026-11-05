# Movie Watchlist REST API

A cloud-hosted REST API developed for a Cloud Computing midterm project using Python and Microsoft Azure Functions.

## Project Overview

The Movie Watchlist API allows users to create, retrieve, update, and delete movies from a personal watchlist. Each movie contains a unique ID, title, director, genre, release year, watched status, and optional rating.

The application uses an in-memory Python dictionary to store movies. Data is temporary and may be lost when the Azure Functions application restarts or scales.

## Technologies Used

- Python 3.13
- Microsoft Azure Functions (Python v2 programming model)
- Azure Flex Consumption hosting
- Azure Managed Identity and Azure RBAC for runtime storage access
- Thunder Client for API testing
- Git and GitHub for version control

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/movies` | Create a movie |
| GET | `/api/movies` | Retrieve all movies |
| PUT | `/api/movies/{movie_id}` | Update an existing movie |
| DELETE | `/api/movies/{movie_id}` | Delete an existing movie |

## Authentication

Requests must include a valid API key in the HTTP header:

`X-API-Key: YOUR_API_KEY`

The API key is configured using the `MOVIE_API_KEY` environment variable. Actual credentials are not included in the source code.

## Example Movie

```json
{
  "title": "The Dark Knight",
  "director": "Christopher Nolan",
  "genre": "Action",
  "year": 2008,
  "watched": true,
  "rating": 10
}
```

## HTTP Response Codes

- `200 OK` — Successful retrieval, update, or deletion
- `201 Created` — Movie created successfully
- `400 Bad Request` — Invalid request data
- `401 Unauthorized` — Missing or invalid API key
- `404 Not Found` — Movie does not exist

## Running Locally

1. Install Python and Azure Functions Core Tools v4.
2. Clone the repository.
3. Create and activate a Python virtual environment.
4. Install dependencies using `pip install -r requirements.txt`.
5. Create a `local.settings.json` file with `AzureWebJobsStorage`, `FUNCTIONS_WORKER_RUNTIME`, and `MOVIE_API_KEY` settings.
6. Start Azurite for local Azure Storage emulation.
7. Run `func start`.

The API is available locally at `http://localhost:7071/api/movies`.

## Limitations

The API uses temporary in-memory storage rather than a persistent database. Movie records may disappear after application restarts, scaling events, or changes in the Python worker process.

This behavior is an accepted limitation of the project's required in-memory repository design.