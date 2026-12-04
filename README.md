# Blottr: Spatial Incident Management System

Blottr is a web-based incident blotter platform for police stations and barangay offices in Cebu City. Personnel log incidents, pin each one on an interactive map, attach evidence, and review patterns through a dashboard, a hotspot map and printable reports.

Built with Django and Supabase (PostgreSQL + PostGIS) for CSIT327 (Information Management 2).

## Features

- **Accounts:** registration, login and logout. New accounts stay inactive until a Station Admin approves them.
- **Dashboard:** incident counts, barangay alert levels, weekly trends and recent incidents.
- **Incident entry:** web form with a map pin picker. Pins outside the selected barangay's boundary are rejected.
- **Incident log:** the 50 most recent incidents, with quick filters (today, last 7 days, open, violent, missing persons, with evidence).
- **Incident details:** full record, status updates and a nearby incident search (100 m to 2 km).
- **Evidence vault:** file uploads attached to an incident, visible only to users with access to that incident.
- **Hotspot map:** heat layer, category filter and date range filter.
- **Reports:** printable district summary with a map, plus report history (Station Admin).
- **User management:** approve, reject and assign roles to accounts (Station Admin).
- **Profile and settings:** profile editing, password change and dark mode, all from the user menu.

## Roles

| Role | Area of access | Update status | Reports and user management |
|---|---|---|---|
| Officer | Barangays covered by their station, plus citywide map pins | Yes | No |
| Barangay Desk | Their own barangay | No | No |
| Station Admin | Barangays covered by their station, plus citywide map pins | Yes | Yes |

One station can cover many barangays.

## Alert Levels

Based on unresolved (open or under investigation) incidents that occurred in a barangay in the last 7 days.

| Level | Unresolved incidents |
|---|---|
| High | 5 or more |
| Elevated | 2 to 4 |
| Normal | 0 or 1 |

## Tech Stack

- **Backend:** Python, Django 6.1
- **Database:** Supabase PostgreSQL with PostGIS (spatial queries written in SQL, without GeoDjango)
- **Maps:** Leaflet.js, Leaflet.heat and OpenStreetMap tiles
- **Frontend:** Django templates and CSS

## Setup

### Requirements

- Python 3.12 or newer
- Git
- A Supabase project (the migrations expect PostGIS in Supabase's `extensions` schema)

### Installation

Commands are for Windows PowerShell.

1. Clone the repository and open the `Blottr` folder.

2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install the dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the project root. Never commit this file.

   ```
   DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/postgres
   ```

5. Apply the migrations:

   ```powershell
   python manage.py migrate
   ```

6. Import the barangay boundaries. The first command is a dry run that saves nothing.

   ```powershell
   python manage.py import_boundaries data/cebu_city_barangays.geojson
   python manage.py import_boundaries data/cebu_city_barangays.geojson --save
   ```

7. Create the first administrator account:

   ```powershell
   python manage.py createsuperuser
   ```

8. Start the server:

   ```powershell
   python manage.py runserver
   ```

### First-time configuration

1. Log in to the app at `http://127.0.0.1:8000/` with the superuser account, then open **View profile** once. This creates its profile.
2. Open `http://127.0.0.1:8000/admin/`.
3. Add a **Station**.
4. Edit each **Barangay** the station covers and set its station.
5. Edit the superuser's **Profile**: set the role to **Station Admin** and choose the station.

Other users can then register at `/register/` and be approved under **Manage Users**.

The incident category list fills itself the first time the incident form is opened.

## Main Routes

| Page | Route |
|---|---|
| Dashboard | `/` |
| Register | `/register/` |
| Login | `/login/` |
| Incident log | `/incidents/` |
| New incident | `/incidents/new/` |
| Hotspot map | `/incidents/map/` |
| Report generator | `/incidents/report/` |
| Report history | `/incidents/report/history/` |
| Profile | `/profile/` |
| Manage users | `/profile/users/` |
| Settings | `/settings/` |

## Project Structure

Each feature is its own app (vertical slicing).

```
Blottr/
├── manage.py
├── requirements.txt
├── config/              project settings and root URLs
├── apps/
│   ├── login/           authentication
│   ├── register/        account creation
│   ├── home/            dashboard and analytics
│   ├── incidents/       incidents, evidence, map, reports, boundaries
│   ├── user_profile/    profiles, roles, access rules, user management
│   └── user_settings/   per-user settings
├── templates/           shared layouts and one folder per feature
├── static/              CSS and JavaScript
├── data/                Cebu City barangay boundaries (GeoJSON)
└── docs/                entity-relationship diagram
```

## Database

The physical ERD is in [`docs/erd.mmd`](docs/erd.mmd).

- `incidents_incidentreport.location_point` is a PostGIS geography point generated from `latitude` and `longitude`.
- `incidents_barangay.boundary_geometry` is a PostGIS MultiPolygon.
- Both spatial columns have GiST indexes.
- Uploaded evidence is stored on the server in `media/`; the database keeps the file path.

## Limitations

- Built for academic demonstration. The development configuration is not safe for deployment.
- No SMS or email alerts.
- No integration with national law enforcement databases or court registries.
- No automatic address geocoding.
- No native mobile app.

## Author

Iren Nathaleigh L. Guinita, CSIT327 F2