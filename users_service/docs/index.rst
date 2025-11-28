.. Smart Meeting Room - Users Service documentation master file

========================================================
Smart Meeting Room Management System - Users Service
========================================================

**Team Members:** Najla Sadek & Jassem El Danaf

**Course:** Software Tools Lab - Fall 2025-2026

**American University of Beirut**

Overview
========

The Users Service is a core microservice of the Smart Meeting Room Management System that handles:

* User authentication and authorization
* User profile management
* Role-Based Access Control (RBAC)
* JWT token generation and validation
* User booking history
* Six user roles: Admin, Regular User, Facility Manager, Moderator, Auditor, and Service Account

Architecture
============

The service is built using:

* **FastAPI**: Modern Python web framework
* **SQLAlchemy**: ORM for database operations
* **PostgreSQL**: Relational database
* **Pydantic**: Data validation
* **JWT**: Secure authentication
* **Docker**: Containerization

Service runs on port **9001** and provides RESTful APIs for all user operations.

Key Features
============

Authentication & Authorization
------------------------------

* JWT-based authentication
* Password hashing with bcrypt
* Role-based access control (RBAC)
* Six distinct user roles with specific permissions

User Management
---------------

* User registration with validation
* Profile updates
* Account deletion
* User search by username
* View all users (admin only)

Security Features
-----------------

* Password complexity requirements
* SQL injection prevention
* Input validation and sanitization
* Audit logging (Part II Enhancement)

Part II Enhancements
====================

1. **Advanced Health Checks**: Comprehensive health monitoring with database, memory, and CPU metrics
2. **Auditing and Logging**: Complete audit trail of authentication events and API requests

API Documentation
=================

.. toctree::
   :maxdepth: 2
   :caption: API Modules:

   modules/main
   modules/auth
   modules/models
   modules/schemas
   modules/routers
   modules/health
   modules/audit

Database Models
===============

.. automodule:: app.models
   :members:
   :undoc-members:
   :show-inheritance:

Authentication System
=====================

.. automodule:: app.auth
   :members:
   :undoc-members:
   :show-inheritance:

API Schemas
===========

.. automodule:: app.schemas
   :members:
   :undoc-members:
   :show-inheritance:

Main Application
================

.. automodule:: app.main
   :members:
   :undoc-members:
   :show-inheritance:

API Endpoints
=============

Authentication Endpoints
------------------------

.. automodule:: app.routers.auth
   :members:
   :undoc-members:
   :show-inheritance:

User Management Endpoints
--------------------------

.. automodule:: app.routers.users
   :members:
   :undoc-members:
   :show-inheritance:

Health Check Endpoint
---------------------

.. automodule:: app.health
   :members:
   :undoc-members:
   :show-inheritance:

Audit Logging
=============

.. automodule:: app.audit_logger
   :members:
   :undoc-members:
   :show-inheritance:

Middleware
==========

.. automodule:: app.middleware
   :members:
   :undoc-members:
   :show-inheritance:

CRUD Operations
===============

.. automodule:: app.crud
   :members:
   :undoc-members:
   :show-inheritance:

Dependencies
============

.. automodule:: app.dependencies
   :members:
   :undoc-members:
   :show-inheritance:

API Endpoints Reference
=======================

Authentication
--------------

POST /api/v1/auth/register
~~~~~~~~~~~~~~~~~~~~~~~~~~~
Register a new user account.

**Request Body:**

.. code-block:: json

   {
     "username": "string",
     "email": "user@example.com",
     "password": "SecurePass@123",
     "name": "Full Name",
     "role": "regular_user"
   }

**Response:** 201 Created with user details

POST /api/v1/auth/login
~~~~~~~~~~~~~~~~~~~~~~~
Authenticate user and receive JWT token.

**Request Body:**

.. code-block:: json

   {
     "username": "string",
     "password": "string"
   }

**Response:** 200 OK with access token

User Management
---------------

GET /api/v1/users/me
~~~~~~~~~~~~~~~~~~~~
Get current authenticated user profile.

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK with user details

GET /api/v1/users
~~~~~~~~~~~~~~~~~
Get all users (Admin only).

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK with list of users

GET /api/v1/users/{username}
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Get specific user by username.

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK with user details

PUT /api/v1/users/{user_id}
~~~~~~~~~~~~~~~~~~~~~~~~~~~
Update user profile.

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK with updated user

DELETE /api/v1/users/{user_id}
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Delete user account (Admin only).

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK

GET /api/v1/users/{user_id}/bookings
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Get user's booking history.

**Headers:** Authorization: Bearer {token}

**Response:** 200 OK with booking list

Health Check
------------

GET /health
~~~~~~~~~~~
Check service health and metrics.

**Response:** 200 OK with health status, database connectivity, memory, and CPU metrics

User Roles & Permissions
=========================

Admin
-----
* Full access to all endpoints
* Create, read, update, delete users
* Assign roles
* Reset passwords
* View any user's booking history

Regular User
------------
* Manage own profile
* View own booking history
* Cannot access other users' data

Facility Manager
----------------
* Everything a Regular User can do
* Manage rooms (in Rooms Service)
* View all bookings for planning

Moderator
---------
* Moderate reviews only
* Flag/unflag reviews
* View review reports

Auditor
-------
* Read-only access to all data
* Access to audit logs
* No write permissions

Service Account
---------------
* API-to-API communication
* Least-privilege access
* Used for inter-service calls

Error Codes
===========

The service returns standard HTTP status codes:

* **200 OK**: Successful request
* **201 Created**: Resource created successfully
* **400 Bad Request**: Invalid input data
* **401 Unauthorized**: Authentication required or failed
* **403 Forbidden**: Insufficient permissions
* **404 Not Found**: Resource not found
* **422 Unprocessable Entity**: Validation error
* **500 Internal Server Error**: Server error

Testing
=======

Unit Tests
----------

The service includes comprehensive unit tests using pytest:

* Authentication tests
* User management tests
* RBAC tests
* Error handling tests

Run tests with:

.. code-block:: bash

   pytest tests/
   pytest --cov=app --cov-report=html

Deployment
==========

Docker Deployment
-----------------

The service runs in a Docker container:

.. code-block:: bash

   docker-compose up -d users_service

Environment Variables
---------------------

Required environment variables:

* ``DATABASE_URL``: PostgreSQL connection string
* ``SECRET_KEY``: JWT secret key
* ``ALGORITHM``: JWT algorithm (HS256)
* ``ACCESS_TOKEN_EXPIRE_MINUTES``: Token expiration time
* ``SERVICE_NAME``: Service name
* ``SERVICE_PORT``: Service port (9001)

Contributing
============

Team Members
------------

* **Najla Sadek**: Implementation and testing
* **Jassem El Danaf**: Implementation and testing

References
==========

* FastAPI Documentation: https://fastapi.tiangolo.com/
* SQLAlchemy Documentation: https://www.sqlalchemy.org/
* JWT Documentation: https://jwt.io/
* Pydantic Documentation: https://pydantic-docs.helpmanual.io/

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
