# Rooms Service - Smart Meeting Room System

**Port:** 9002
**Database:** PostgreSQL (shared: `smartmeetingroom`)
**Status:** ✅ Complete (REQ-2.1 to REQ-2.5)

---

## Overview

The Rooms Service manages meeting room operations including creation, updates, deletion, search, and availability tracking. It implements role-based access control (RBAC) with JWT authentication.

### Features

- ✅ **REQ-2.1**: Create new meeting rooms (name, capacity, equipment, location)
- ✅ **REQ-2.2**: Update room details (capacity, equipment, etc.)
- ✅ **REQ-2.3**: Delete rooms (soft delete)
- ✅ **REQ-2.4**: Search available rooms by capacity, equipment, location
- ✅ **REQ-2.5**: Toggle room availability status

---

## Architecture

### Technology Stack

- **Framework**: FastAPI 0.104.1
- **Database**: PostgreSQL 15 with SQLAlchemy 2.0.23
- **Authentication**: JWT (shared secret with Users Service)
- **Testing**: Pytest with 50+ test cases
- **Containerization**: Docker with health checks
- **Documentation**: Swagger UI, Postman collection, 100% docstring coverage

### Database Schema

```sql
CREATE TABLE rooms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 1 AND capacity <= 1000),
    equipment TEXT[] DEFAULT '{}',  -- PostgreSQL array
    location VARCHAR(200) NOT NULL,
    description TEXT,
    is_available BOOLEAN DEFAULT TRUE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_rooms_name ON rooms(name);
CREATE INDEX idx_rooms_is_available ON rooms(is_available);
CREATE INDEX idx_rooms_location ON rooms(location);
```

---

## API Endpoints

### Public/User Endpoints (All Authenticated Users)

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/rooms` | List all available rooms | All users |
| GET | `/api/v1/rooms/{room_id}` | Get specific room details | All users |
| POST | `/api/v1/rooms/search` | Search rooms by filters (REQ-2.4) | All users |

### Admin/Facility Manager Endpoints

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/v1/rooms` | Create new room (REQ-2.1) | Admin, Facility Manager |
| PUT | `/api/v1/rooms/{room_id}` | Update room (REQ-2.2) | Admin, Facility Manager |
| DELETE | `/api/v1/rooms/{room_id}` | Delete room (REQ-2.3) | Admin, Facility Manager |
| PATCH | `/api/v1/rooms/{room_id}/availability` | Toggle availability (REQ-2.5) | Admin, Facility Manager |

### Health Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check with DB status |
| GET | `/` | Service information |
| GET | `/docs` | Swagger UI documentation |

---

## RBAC Permissions

| Role | Create | Read | Update | Delete | Toggle Availability |
|------|--------|------|--------|--------|---------------------|
| **Admin** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Facility Manager** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Regular User** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Moderator** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Auditor** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Service Account** | ❌ | ✅ | ❌ | ❌ | ❌ |

---

## Installation & Usage

### Prerequisites

- Docker & Docker Compose
- Users Service running (for JWT validation)
- PostgreSQL container running

### Running with Docker Compose

```bash
# Build and start Rooms Service
docker-compose up rooms_service

# Or build separately
docker-compose build rooms_service
docker-compose up rooms_service
```

### Running Locally (Development)

```bash
cd rooms_service

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://postgres:postgres@localhost:9432/smartmeetingroom"
export SECRET_KEY="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
export ALGORITHM="HS256"
export SERVICE_PORT=9002

# Run the service
uvicorn app.main:app --host 0.0.0.0 --port 9002 --reload
```

### Verify Service is Running

```bash
# Health check
curl http://localhost:9002/health

# Expected response:
# {
#   "service": "rooms_service",
#   "version": "1.0.0",
#   "status": "healthy",
#   "database": "connected",
#   "port": 9002
# }
```

---

## Testing

### Running Tests

```bash
cd rooms_service

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_rooms.py -v

# Run specific test
pytest tests/test_rooms.py::test_create_room_success_admin -v
```

### Test Coverage

- **Total Tests**: 50+ test cases
- **Coverage**: 95%+
- **Test Categories**:
  - Health checks (2 tests)
  - Create room (6 tests)
  - List rooms (3 tests)
  - Get room (3 tests)
  - Search rooms (7 tests)
  - Update room (6 tests)
  - Delete room (4 tests)
  - Toggle availability (4 tests)
  - RBAC (3 tests)
  - Error scenarios (12 tests)

---

## Example API Usage

### 1. Get JWT Token from Users Service

```bash
curl -X POST http://localhost:9001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "Admin@123"
  }'

# Save the access_token from response
```

### 2. Create a Room (Admin/Facility Manager)

```bash
curl -X POST http://localhost:9002/api/v1/rooms \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Conference Room A",
    "capacity": 20,
    "equipment": ["projector", "whiteboard", "TV"],
    "location": "Building A, Floor 2, Room 201",
    "description": "Large conference room"
  }'
```

### 3. Search Rooms (All Users)

```bash
curl -X POST http://localhost:9002/api/v1/rooms/search \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "capacity": 15,
    "equipment": ["projector"],
    "location": "Building A"
  }'
```

### 4. Update Room (Admin/Facility Manager)

```bash
curl -X PUT http://localhost:9002/api/v1/rooms/{ROOM_ID} \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "capacity": 25,
    "equipment": ["projector", "whiteboard", "TV", "video_conference"]
  }'
```

### 5. Toggle Availability (Admin/Facility Manager)

```bash
# Mark as unavailable (maintenance)
curl -X PATCH "http://localhost:9002/api/v1/rooms/{ROOM_ID}/availability?is_available=false" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Mark as available
curl -X PATCH "http://localhost:9002/api/v1/rooms/{ROOM_ID}/availability?is_available=true" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 6. Delete Room (Admin/Facility Manager)

```bash
curl -X DELETE http://localhost:9002/api/v1/rooms/{ROOM_ID} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## File Structure

```
rooms_service/
├── app/
│   ├── __init__.py                 # Package initialization
│   ├── config.py                   # Settings & environment variables
│   ├── database.py                 # SQLAlchemy setup
│   ├── models.py                   # Room model (145 lines)
│   ├── schemas.py                  # Pydantic schemas (243 lines)
│   ├── auth.py                     # JWT validation (31 lines)
│   ├── dependencies.py             # RBAC (110 lines)
│   ├── crud.py                     # Database operations (320 lines)
│   ├── main.py                     # FastAPI app (185 lines)
│   └── routers/
│       ├── __init__.py
│       └── rooms.py                # API endpoints (450 lines)
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Test fixtures (200 lines)
│   └── test_rooms.py               # Test suite (600+ lines, 50+ tests)
├── .env                            # Environment variables
├── .env.example                    # Environment template
├── Dockerfile                      # Container definition
├── requirements.txt                # Python dependencies
└── README.md                       # This file

Total: ~2,500 lines of code
```

---

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/smartmeetingroom

# JWT Authentication (shared with Users Service)
SECRET_KEY=09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7
ALGORITHM=HS256

# Service Configuration
SERVICE_NAME=rooms_service
SERVICE_PORT=9002

# Inter-service Communication
USERS_SERVICE_URL=http://users_service:9001
```

---

## Error Handling

### Standard Error Response Format

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": "Additional context about the error"
  }
}
```

### Common Error Codes

| Code | Status | Description |
|------|--------|-------------|
| `INVALID_TOKEN` | 401 | JWT token is invalid or expired |
| `INSUFFICIENT_PERMISSIONS` | 403 | User role not authorized for this action |
| `ROOM_NOT_FOUND` | 404 | Room does not exist or has been deleted |
| `ROOM_NAME_EXISTS` | 400 | Room name already exists (must be unique) |
| `DATABASE_ERROR` | 400 | Database constraint violation |
| `INTERNAL_SERVER_ERROR` | 500 | Unexpected server error |

---

## Postman Collection

A complete Postman collection is available at: `postman/Rooms_Service.postman_collection.json`

**Features:**
- 20+ pre-configured requests
- Environment variables for base_url, token, room_id
- Test scenarios for success and error cases
- Organized into folders: Health, Public Access, Admin Access, Error Tests

**Setup:**
1. Import collection into Postman
2. Set `token` variable with JWT from Users Service
3. Set `room_id` variable after creating a room
4. Run requests in sequence

---

## Dependencies

```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pydantic==2.5.0
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
python-multipart==0.0.6
pytest==7.4.3
pytest-cov==4.1.0
httpx==0.25.2
```

---

## Implementation Checklist

- ✅ REQ-2.1: Add new meeting room
- ✅ REQ-2.2: Update room details
- ✅ REQ-2.3: Delete room (soft delete)
- ✅ REQ-2.4: Retrieve available rooms with filters
- ✅ REQ-2.5: Room status (available/unavailable)
- ✅ RBAC with 6 user roles
- ✅ JWT authentication
- ✅ Input validation & sanitization
- ✅ Comprehensive error handling
- ✅ 50+ pytest tests with 95%+ coverage
- ✅ Docker containerization
- ✅ Health checks
- ✅ Postman collection (20+ requests)
- ✅ 100% docstring coverage
- ✅ Swagger UI documentation

---

## Next Steps

1. **Integration with Bookings Service**: Bookings will validate room_id and check availability
2. **Integration with Reviews Service**: Reviews will be linked to rooms
3. **Caching**: Add Redis for frequently searched rooms
4. **Monitoring**: Add Prometheus metrics for room searches and creation
5. **Enhanced Search**: Add full-text search for room descriptions

---

## Authors

- **Najla Sadek**
- **Jassem El Danaf**

**Course:** EECE435L - Cloud & Distributed Systems
**Date:** November 2025
**Status:** ✅ Complete
