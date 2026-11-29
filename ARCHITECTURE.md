# ARCHITECTURE.md

## Stack
- Browser: HTML, CSS and forms.
- Application: Python 3 + Flask.
- Templates: Jinja2.
- Database: SQLite.
- Password hashing: Werkzeug.
- Configuration: `.env` loaded with python-dotenv.

## Architecture diagram

```mermaid
flowchart TD
    C[Customer Browser] -->|HTTPS in deployment| F[Flask Application]
    O[Owner Browser] -->|HTTPS in deployment| F
    F --> AUTH[Customer / Owner Authentication]
    F --> P[Purchase Code Verification]
    F --> R[Reward Redemption]
    F --> A[Owner Management]
    AUTH --> DB[(SQLite Database)]
    P --> DB
    R --> DB
    A --> DB
    DB --> U[Users and Points]
    DB --> PC[Hashed Purchase Codes]
    DB --> RW[Rewards]
    DB --> TX[Transactions and Redemptions]
```

## Main data model
- `users`: customer name, unique email, password hash and current points balance.
- `purchase_codes`: unique hash, point value, optional customer who used it, timestamps.
- `rewards`: reward title, description, point cost and active status.
- `redemptions`: customer, reward, points spent and timestamp.
- `point_transactions`: append-only-style record of earned/redeemed points.
- `attempts`: recent IP attempts used for basic throttling.

## Main flows
1. Registration: validate inputs, hash password, create user.
2. Purchase verification: normalize code, hash it, find unused code, associate it with customer and award points.
3. Reward redemption: check reward is active and customer has enough points; deduct points and create redemption/transaction records.
4. Owner management: authenticated owner views dashboard, generates codes, adds rewards and toggles reward availability.

## Trust boundaries
- Browser input is untrusted; all point calculations and eligibility checks happen on the server.
- Secrets are loaded from `.env`; `.env` is ignored by Git.
- Purchase codes are hashed at rest.
- The prototype uses a basic CSRF token pattern and should be upgraded to Flask-WTF for production.
