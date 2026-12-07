# ArtistHub

ArtistHub is a Flask backend application that helps independent music artists organize their promotional tasks.

## Project Overview

ArtistHub is designed to help independent artists manage their music careers in one place. Artists will be able to create, view, update, complete, and delete promotional tasks.

## Planned Features

- Create and manage promotional tasks.
- Track music marketing activities.
- Organize music release promotion.
- Secure artist accounts and private task data.

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- SQLite (development database)

## Setup

1. Clone the repository:

   
   git clone https://github.com/makiyadavis1/artist-hub-backend.git
   cd artist-hub-backend
  

2. Create a virtual environment:

   
   python3 -m venv venv
   

3. Activate the virtual environment:

   
   source venv/bin/activate
   

4. Install dependencies:

   
   pip install -r requirements.txt
   

5. Set up your environment variables (see below).

6. Run the application:

   
   python run.py
   

## Environment Variables

Create a `.env` file by copying `.env.example`:


   cp .env.example .env


Update the values in `.env`:

- `DATABASE_URL`: Specifies which database the application connects to. Development currently uses SQLite.
- `JWT_SECRET_KEY`: A private secret key used to secure authentication tokens.

**Important:** Never upload your `.env` file or share your secret key publicly.

## Database Migrations

ArtistHub uses Flask-Migrate to manage database changes.

Once database models have been created, use these commands:

1. Initialize migrations (first time only):

   
   flask --app run.py db init
   

2. Generate a migration after making model changes:

  
   flask --app run.py db migrate -m "Describe your changes"
 

3. Apply migrations to the database:

  
   flask --app run.py db upgrade
  

The migration initialization command only needs to be run once per project. Future database changes generally require the migrate and upgrade commands.
------------------------------------------------------------------
## Run with Docker Compose

### 1. Environment variables

Create your local `.env` file from the example:


   cp .env.example .env


Update `.env` with your local configuration:

- `JWT_SECRET_KEY` — a strong, randomly generated secret used to sign authentication tokens.
- `JWT_ACCESS_TOKEN_EXPIRES` — token expiration time in seconds.
- `DATABASE_URL` — database connection string.

**Important:**
- `.env.example` is a template. Docker Compose loads `.env`, not `.env.example`.
- Never commit `.env` or expose its secrets.
- In Docker Compose, `DATABASE_URL` is configured for the PostgreSQL service and overrides any value loaded from `.env`.

The PostgreSQL connection string format is:


   postgresql+psycopg://USERNAME:PASSWORD@db:5432/DATABASE_NAME


The hostname `db` refers to the PostgreSQL service defined in `docker-compose.yml`.

### 2. Start the services

Build the application image and start the web and database services:


   docker compose up --build

To run the services in the background:


   docker compose up -d --build


Check their status:


   docker compose ps


### 3. Run database migrations
Run this after the first docker compose up or whenever you change models and create a new migration.
Apply pending database migrations inside the running web container:


   docker compose exec web flask --app 'artist_hub:create_app("dev")' db upgrade


### 4. Verify the API

Check the health endpoint:


   GET http://localhost:8000/health


Expected response:


   {
   "status": "ok"
   }

Verify authentication and task functionality:

1. Register a user using `POST /auth/register`.
2. Log in using `POST /auth/login` and obtain an access token.
3. Create a task using `POST /tasks` with the access token in the Bearer authorization header.
4. Retrieve the task using `GET /tasks/<id>`.

### 5. Optional: Verify database persistence

Restart the Compose services:


   docker compose restart


Retrieve the previously created task again. If it still exists, the PostgreSQL data volume is persisting records across container restarts.

**Note:** Restarting containers does not delete the named PostgreSQL volume. Avoid `docker compose down -v` when you want to preserve local database data.