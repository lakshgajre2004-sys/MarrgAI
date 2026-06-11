# MargAI — Smart Route Optimizer

A congestion-aware dynamic navigation system for Bengaluru using ML + graph algorithms. It computes optimal paths between coordinates by considering real-time traffic levels, potholes severity, and active construction zones.

---

## Tech Stack

- **Frontend**: React (Vite, React-Leaflet for interactive mapping, TailwindCSS for custom styling, Lucide React for iconography)
- **Backend**: FastAPI (Python 3.11, NetworkX for graph pathfinding/Dijkstra, Uvicorn as the ASGI server)
- **Database**: PostgreSQL with PostGIS extensions (SQLAlchemy & GeoAlchemy2 for spatial query processing)
- **Machine Learning**: 
  - XGBoost (for temporal congestion classification)
  - LSTM (TensorFlow-based speed forecasting)
  - RandomForest (for road condition and pothole severity estimation)

---

## How to Run

### Backend Setup & Run

1. **Navigate to the backend directory and create a virtual environment:**
   ```bash
   cd backend
   python -m venv venv
   source venv/Scripts/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the `backend/` directory:
   ```env
   DATABASE_URL=postgresql://postgres:username_here@localhost:5432/smartroute
   CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
   ```
   *(Update with your local database username and password)*

4. **Run spatial DB setup & seeding:**
   ```bash
   python seed.py
   ```
   *(Populates the road network, 144,000 traffic logs, 50 active potholes, and 10 construction zones)*

5. **Start the FastAPI server:**
   ```bash
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Backend documentation is available at `http://localhost:8000/docs`.

---

### Frontend Setup & Run

1. **Navigate to the frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install node dependencies:**
   ```bash
   npm install
   ```

3. **Start the development server:**
   ```bash
   npm run dev -- --host 0.0.0.0 --port 3000
   ```
   Open the application in your browser at `http://localhost:3000`.

---

## API Endpoints Reference

| Method | Endpoint | Request Body / Params | Description |
| :--- | :--- | :--- | :--- |
| **POST** | `/api/route/find` | `{ origin: {lat, lng}, destination: {lat, lng}, mode: 'fastest'\|'smoothest'\|'safest', departure_time }` | Computes the primary and alternative paths. Colors segments by hazards. |
| **POST** | `/api/hazards/report` | `{ lat, lng, severity, description, photo_url, reported_by }` | Citizen pothole report with Base64 image payload. |
| **POST** | `/api/hazards/construction` | `{ name, lat, lng, radius_m, start_date, end_date, severity, description }` | Administrative addition of construction zones; affects near segments. |
| **GET** | `/api/hazards/active` | `?bounds=lat1,lng1,lat2,lng2` | Returns active construction zones and potholes in map viewport. |
| **PUT** | `/api/hazards/potholes/{id}/verify` | None | Verifies citizen reported pothole hazards. |
| **POST** | `/api/predict/traffic` | `{ road_segment_id, timestamp, weather }` | Runs XGBoost inference to predict congestion categories. |
| **POST** | `/api/predict/pothole` | `{ road_age_years, complaint_count_30d, days_since_repair, road_type, locality_tier }` | Runs RandomForest to predict road condition scores. |

---

## UI Verification Screenshot

![MargAI Bengaluru Navigation UI Screenshot](screenshots/current.png)
