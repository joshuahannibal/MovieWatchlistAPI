# Movie Watchlist REST API

A cloud-hosted REST API developed for a Cloud Computing final project using Python and Microsoft Azure Functions. This project extends the original midterm API with persistent storage, secure secret management, automated workflows, and cloud monitoring.

## Project Overview

The Movie Watchlist API allows users to create, retrieve, update, and delete movies from a watchlist. Each movie contains a unique ID, title, director, genre, release year, watched status, rating, and classic movie classification.

Movie records are stored in Azure Table Storage, allowing data to persist across application restarts and scaling events.

The application also includes automated batch validation, API key authentication, email notifications, and centralized monitoring.

## Technologies Used

- Python 3.13
- Microsoft Azure Functions (Python v2 programming model)
- Azure Flex Consumption hosting
- Azure Table Storage
- Azure Key Vault
- Azure Managed Identity
- Azure Role-Based Access Control (RBAC)
- Azure Logic Apps
- Azure Application Insights
- Azure Monitor OpenTelemetry
- Azure Dashboard
- Azurite for local storage emulation
- Thunder Client for API testing
- Visual Studio Code
- Git and GitHub

## Cloud Architecture

The application uses the following Azure services:

| Service | Purpose |
|---|---|
| Azure Functions | Hosts the REST API and processes HTTP requests |
| Azure Table Storage | Provides persistent movie storage |
| Azure Key Vault | Securely stores the API authentication key |
| Managed Identity | Allows Azure services to authenticate without hardcoded service credentials |
| Azure Logic Apps | Automates batch validation and email notifications |
| Application Insights | Collects application telemetry, logs, dependencies, and custom events |
| Azure Dashboard | Provides centralized visualization of application health and activity |

## Deployed API

Base URL:

https://josh-movie-watchlist-api-f6b6ejeqfuckckcs.northcentralus-01.azurewebsites.net/api

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/movies` | Create a new movie |
| GET | `/api/movies` | Retrieve all movies |
| PUT | `/api/movies/{movie_id}` | Update an existing movie |
| DELETE | `/api/movies/{movie_id}` | Delete an existing movie |
| PATCH | `/api/movies/validate` | Validate and update classic movie classifications |

All endpoints require API key authentication.

## Authentication and Security

Requests must include a valid API key in the HTTP header:

```http
X-API-Key: YOUR_API_KEY
```

The production API key is stored as a secret in Azure Key Vault rather than directly in the application source code.

The Azure Function App uses a managed identity to retrieve the secret from Key Vault and access Azure Table Storage.

Azure RBAC permissions provide the application with the necessary access to these resources.

The Logic App also uses a managed identity to retrieve the API key securely from Key Vault.

Requests containing missing or invalid API keys return `401 Unauthorized`.

Actual API keys and sensitive local configuration files are excluded from the GitHub repository.

## Movie Data Model

| Field | Type | Description |
|---|---|---|
| id | String | Automatically generated UUID |
| title | String | Movie title |
| director | String | Movie director |
| genre | String | Movie genre |
| year | Integer | Release year |
| watched | Boolean | Whether the movie has been watched |
| rating | Number | Movie rating |
| isClassic | Boolean | Classification assigned by batch validation |

The `id` and `isClassic` fields are managed by the application.

## Example API Requests

### Create a Movie

`POST /api/movies`

```json
{
  "title": "Jurassic Park",
  "director": "Steven Spielberg",
  "genre": "Adventure",
  "year": 1993,
  "watched": true,
  "rating": 9
}
```

Example response: `201 Created`

```json
{
  "id": "9252d852-565b-47d9-8272-0d06d26e3e44",
  "title": "Jurassic Park",
  "director": "Steven Spielberg",
  "genre": "Adventure",
  "year": 1993,
  "watched": true,
  "rating": 9,
  "isClassic": false
}
```

### Retrieve Movies

`GET /api/movies`

Returns a JSON array containing all stored movie records.

Expected response: `200 OK`

### Update a Movie

`PUT /api/movies/{movie_id}`

Replace `{movie_id}` with the UUID returned when the movie was created.

Example request:

```json
{
  "rating": 10,
  "genre": "Sci-Fi/Adventure"
}
```

Expected response: `200 OK`

The API updates the supplied fields and preserves the existing values of fields that were not included in the request.

### Delete a Movie

`DELETE /api/movies/{movie_id}`

Expected response: `200 OK`

The response includes a deletion confirmation and the deleted movie record.

### Batch Validate Movies

`PATCH /api/movies/validate`

No request body is required.

Example response: `200 OK`

```json
{
  "updatedCount": 2,
  "timestamp": "2026-12-04T02:57:31Z"
}
```

## Batch Validation Business Rule

The batch validation endpoint evaluates all movies stored in Azure Table Storage.

- Movies released before 2000 are classified as classics.
- Movies released in 2000 or later are not classified as classics.
- Movies without a release year are not classified as classics.
- Only records with an incorrect `isClassic` value are updated.

For example:

| Movie | Release Year | isClassic |
|---|---|---|
| The Godfather | 1972 | true |
| Jurassic Park | 1993 | true |
| The Dark Knight | 2008 | false |
| Interstellar | 2014 | false |

The endpoint returns the number of modified records and a UTC timestamp.

The validation process is idempotent. Running it repeatedly without changing any movie records produces an updated count of zero once all classifications are correct.

## HTTP Response Codes

| Status Code | Description |
|---|---|
| 200 OK | Successful retrieval, update, deletion, or batch validation |
| 201 Created | Movie successfully created |
| 400 Bad Request | Invalid JSON or invalid request data |
| 401 Unauthorized | Missing or invalid API key |
| 404 Not Found | Movie does not exist or movie ID is invalid |
| 500 Internal Server Error | Storage operation or batch validation failure |

## Persistent Storage

Movie records are stored in the `Movies` table within Azure Table Storage.

The storage repository supports creating, retrieving, updating, deleting, and validating movie entities.

Unlike the original midterm implementation, movie data is not stored in an in-memory Python dictionary.

Data persistence was verified by restarting the deployed Azure Function App and successfully retrieving previously stored movie records.

Local development uses Azurite to emulate Azure Storage.

## Automated Validation with Azure Logic Apps

The Logic App automatically executes batch validation using a recurrence trigger.

Workflow:

1. Recurrence trigger starts the workflow.
2. Get API Key retrieves the authentication secret from Azure Key Vault.
3. Validate Movies sends an authenticated PATCH request to the API.
4. Send Success Email sends a notification if validation succeeds.
5. Send Failure Email sends a notification if validation fails, is skipped, or times out.

Sensitive workflow inputs and secret retrieval outputs are protected using secure input and output settings.

Success notifications include:

- Validation status
- Number of movies updated
- UTC validation timestamp
- Workflow run ID

Failure notifications include:

- Validation action status
- HTTP status code, when available
- UTC timestamp
- Workflow run ID

Both successful and unsuccessful workflow executions were tested and verified through Azure Logic App run history and received email notifications.

## Application Monitoring

Azure Application Insights and Azure Monitor OpenTelemetry provide monitoring and diagnostic capabilities.

Collected telemetry includes:

- API request volume
- HTTP response codes
- Request duration
- Application logs
- Azure Table Storage dependencies
- Azure Key Vault dependencies
- Custom validation events
- Live Metrics

The application generates a custom event named `ValidationTriggered` after successful batch validation.

The event includes:

- `updatedCount`
- `validationTimestamp`
- `status`

Example KQL query:

```kusto
customEvents
| where timestamp > ago(7d)
| where name == "ValidationTriggered"
| extend updatedCount = toint(customDimensions["updatedCount"])
| extend status = tostring(customDimensions["status"])
| project timestamp, name, updatedCount, status
| order by timestamp desc
```

## Azure Monitoring Dashboard

Dashboard name: `FinalProject-JoshuaHannibal`

The shared Azure Dashboard contains six monitoring tiles:

1. API Health - Request Volume
2. API Health - Response Time
3. Storage - Table Transactions
4. Security - Key Vault Activity
5. Automation - Logic App Runs
6. Custom - Validation Events

[View Azure Monitoring Dashboard](https://portal.azure.com/#@mail.sacredheart.edu/dashboard/arm/subscriptions/268ec2d7-3cfe-4e4f-bd8e-759a9f91ec1d/resourcegroups/joshmoviewatchlistapi2/providers/microsoft.portal/dashboards/7aaa1500-48f1-4062-9bb4-77e9748fb475)

Access requires an authorized Azure account with appropriate permissions.

## Running Locally

### Prerequisites

- Python 3.13
- Azure Functions Core Tools v4
- Visual Studio Code
- Azurite
- Git

### Setup Instructions

Clone the repository:

```bash
git clone https://github.com/joshuahannibal/MovieWatchlistAPI.git
cd MovieWatchlistAPI
```

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local configuration file using the provided example:

```bash
cp local.settings.example.json local.settings.json
```

Replace the placeholder API key in `local.settings.json` with a private local development key.

Start Azurite using Visual Studio Code or the Azurite command-line tool.

Start the Azure Functions application:

```bash
func start
```

The API is available locally at:

http://localhost:7071/api/movies

Include the configured local API key in the `X-API-Key` header when testing requests.

## Configuration

### Local Development

The `local.settings.example.json` file provides a configuration template without actual credentials.

| Setting | Purpose |
|---|---|
| AzureWebJobsStorage | Local Functions runtime storage |
| FUNCTIONS_WORKER_RUNTIME | Python runtime |
| MOVIE_API_KEY | Local development authentication key |
| MOVIE_STORAGE_CONNECTION | Local Azurite storage connection |
| MOVIE_TABLE_NAME | Movie storage table name |

### Azure Production Environment

| Setting | Purpose |
|---|---|
| MOVIE_TABLE_ENDPOINT | Azure Table Storage endpoint |
| MOVIE_TABLE_NAME | Movie storage table name |
| KEY_VAULT_URL | Azure Key Vault endpoint |
| KEY_VAULT_SECRET_NAME | Name of the stored API key secret |
| APPLICATIONINSIGHTS_CONNECTION_STRING | Application Insights telemetry configuration |

Azure-managed runtime storage settings are also configured within the deployed Function App.

Production authentication uses managed identity and Key Vault. The local development API key is not required as a plaintext production application setting.

## Deployment

The API was deployed using the Azure Functions extension in Visual Studio Code.

Deployment process:

1. Install the required Python dependencies.
2. Configure the Azure Function App and required Azure resources.
3. Configure managed identities and Azure RBAC permissions.
4. Configure production environment variables.
5. Deploy the project using Azure Functions: Deploy to Function App.
6. Verify the deployed API using Thunder Client.
7. Verify application telemetry in Application Insights.

The application is hosted using the Azure Functions Flex Consumption plan in North Central US.

## Testing

The application was tested locally and in Azure using Thunder Client.

Verified scenarios include:

- Successful movie creation
- Successful movie retrieval
- Successful movie updates
- Successful movie deletion
- Data persistence after an application restart
- Batch validation of classic movies
- Repeated validation with zero additional updates
- Requests with valid API keys
- Rejection of missing and invalid API keys
- Requests involving nonexistent movies
- Successful Logic App execution
- Failed validation and failure notification
- Application Insights custom events
- Dependency tracking and Live Metrics

## Governance and Security

The project implements cloud governance and security practices through:

- Centralized API key management using Azure Key Vault.
- Managed identity authentication between Azure services.
- Role-based access control.
- Protected workflow inputs and secret outputs.
- Logic App execution history and auditability.
- Centralized application monitoring.
- Git version control and exclusion of sensitive configuration files.

## Repository Structure

```text
MovieWatchlistAPI/
├── function_app.py
├── repository.py
├── requirements.txt
├── host.json
├── local.settings.example.json
├── .gitignore
├── .funcignore
├── .vscode/
└── README.md
```

## Limitations

- The application uses shared API key authentication rather than individual user accounts.
- Azure Functions may experience cold-start latency when the application has been inactive.
- Batch validation uses a fixed release-year rule rather than external movie metadata.
- The application is designed as an educational cloud-hosted REST API rather than a full consumer-facing movie watchlist platform.

## Project Purpose

This project demonstrates the development, deployment, security, automation, monitoring, and governance of a cloud-native application using Microsoft Azure.
