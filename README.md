# Smart Meeting Room Management System

A comprehensive microservices-based meeting room booking and management system built with FastAPI, PostgreSQL, and Docker.

## 🏗️ Architecture

This system consists of 4 independent microservices:

- **Users Service** (Port 9001): User authentication, authorization, RBAC
- **Rooms Service** (Port 9002): Meeting room management and availability
- **Bookings Service** (Port 9003): Booking creation, conflict detection, cancellation
- **Reviews Service** (Port 9004): Room reviews with moderation capabilities

All services communicate through a shared PostgreSQL database and are fully containerized using Docker.

## 🚀 Quick Start

### Prerequisites

- Docker Desktop installed and running
- Docker Compose
- Ports 9001-9004 and 9432 available

### Running the Application

1. Clone the repository:
```bash
git clone <repository-url>
cd smartmeetingroom
```

2. Start all services:
```bash
docker-compose up -d --build
```

3. Verify all containers are healthy:
```bash
docker-compose ps
```

All 5 containers (4 services + PostgreSQL) should show "healthy" status.

### Accessing the Services

- **Users Service API**: http://localhost:9001
- **Rooms Service API**: http://localhost:9002
- **Bookings Service API**: http://localhost:9003
- **Reviews Service API**: http://localhost:9004

Each service has interactive API documentation at `/docs` (Swagger UI):
- http://localhost:9001/docs
- http://localhost:9002/docs
- http://localhost:9003/docs
- http://localhost:9004/docs

## 📋 Features

### Users Service
- User registration and login
- JWT-based authentication
- Role-Based Access Control (RBAC) with 6 roles:
  - admin
  - regular_user
  - facility_manager
  - moderator
  - auditor
  - service_account
- Profile management
- Password reset

### Rooms Service
- Room CRUD operations
- Availability management
- Capacity-based filtering
- Search functionality
- Equipment/amenities tracking

### Bookings Service
- Booking creation with conflict detection
- Time-based availability checking
- Booking cancellation
- User booking history
- Composite database indexes for performance

### Reviews Service
- Room review submission
- Rating system (1-5 stars)
- Moderation/flagging system
- RBAC-enforced review management
- Active/inactive review filtering

## 🔧 Technology Stack

- **Backend**: FastAPI 0.122.0
- **Database**: PostgreSQL 15
- **ORM**: SQLAlchemy 2.0
- **Authentication**: JWT (python-jose)
- **Validation**: Pydantic v2
- **Server**: Uvicorn
- **Containerization**: Docker & Docker Compose
- **API Testing**: Postman

## 📊 Database Schema

Each service manages its own tables:
- **users**: User accounts, authentication, roles
- **rooms**: Meeting room details, capacity, amenities
- **bookings**: Reservations with start/end times
- **reviews**: Room ratings and feedback

9 composite indexes optimize query performance across services.

## 🏥 Health Checks

Each service includes health check endpoints:
```
GET /health
```

Returns:
- Database connection status
- Response time
- Memory usage
- CPU usage
- Service uptime

Health checks run every 30 seconds with 10s timeout and 3 retries.

## 🔒 Security Features

- Password hashing with bcrypt
- JWT token-based authentication
- Role-based authorization
- Input validation with Pydantic
- SQL injection prevention via ORM
- CORS middleware configured
- Secure environment variable management

## 📝 API Documentation

Interactive API documentation is automatically generated and available at:
- Swagger UI: `http://localhost:900X/docs`
- ReDoc: `http://localhost:900X/redoc`

Postman collections are included in the `/postman` directory.

## 🧪 Testing

Each service includes comprehensive test coverage:

```bash
# Run tests in Docker container
docker exec smartmeetingroom_users_service pytest --cov=app --cov-report=html

# Copy coverage report to local
docker cp smartmeetingroom_users_service:/app/htmlcov ./users_service/htmlcov
```

Overall test coverage: **44%** across all modules.

## 📦 Project Structure

```
smartmeetingroom/
├── docker-compose.yml          # Orchestrates all services
├── postman/                    # API test collections
├── users_service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py            # FastAPI application
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic schemas
│   │   ├── crud.py            # Database operations
│   │   ├── auth.py            # JWT & authentication
│   │   ├── dependencies.py    # RBAC & authorization
│   │   └── routers/           # API endpoints
│   └── tests/                 # Pytest test suite
├── rooms_service/
│   └── [similar structure]
├── bookings_service/
│   └── [similar structure]
└── reviews_service/
    └── [similar structure]
```

## 🔄 Development Workflow

1. **Make changes** to service code
2. **Rebuild** specific service:
   ```bash
   docker-compose up -d --build users_service
   ```
3. **View logs**:
   ```bash
   docker-compose logs -f users_service
   ```
4. **Run tests**:
   ```bash
   docker exec smartmeetingroom_users_service pytest
   ```

## 🛠️ Environment Variables

Each service uses these environment variables (configured in docker-compose.yml):

```env
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/smartmeetingroom
SECRET_KEY=<your-secret-key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

## 🐳 Docker Configuration

### Services Configuration
- **Automatic restart**: `restart: unless-stopped`
- **Health checks**: Every 30s with 40s start period
- **Dependencies**: All services depend on PostgreSQL health
- **Network**: Default bridge network for inter-service communication
- **Volumes**: PostgreSQL data persistence

### Resource Usage
Average per service:
- CPU: 0.12-0.14%
- Memory: ~70MB
- PostgreSQL: ~43MB

## 📈 Performance Optimizations

1. **Database Indexes**: 9 composite indexes on frequently queried columns
2. **Connection Pooling**: SQLAlchemy connection pool management
3. **Async Operations**: FastAPI async endpoints where applicable
4. **Health Check Caching**: Efficient health status monitoring
5. **Docker Layer Caching**: Optimized Dockerfile for faster builds

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## 📄 License

This project is for educational purposes as part of a university course.

## 👥 Authors

- Najla Sadek
- Jassem El Danaf

American University of Beirut - 2025

## 🆘 Troubleshooting

### Containers not starting?
```bash
docker-compose down
docker-compose up -d --build
```

### Database connection issues?
```bash
# Check PostgreSQL is healthy
docker-compose ps postgres

# View database logs
docker-compose logs postgres
```

### Port conflicts?
Edit `docker-compose.yml` to change port mappings.

### Clear all data and restart fresh?
```bash
docker-compose down -v  # WARNING: Deletes all data!
docker-compose up -d --build
```

## 📞 Support

For issues or questions, please open an issue on GitHub or contact the authors.

---

**Built with ❤️ using FastAPI, Docker, and PostgreSQL**
