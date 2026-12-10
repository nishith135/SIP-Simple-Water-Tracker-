# Data Model: Google Sign-In and Current User Profile

## Table: `users`

Managed via Alembic migration (`0001_create_users_table.py`).

| Column | Type | Constraints / Default | Notes |
|--------|------|-----------------------|-------|
| `id` | `Integer` | `PRIMARY KEY`, auto-increment | Internal user identifier |
| `name` | `String(255)` | `NOT NULL` | From Google `name` claim (fallback to email local-part if empty) |
| `email` | `String(255)` | `NOT NULL`, `UNIQUE`, indexed | Normalized lowercase email from verified Google token |
| `daily_goal_ml` | `Integer` | `NOT NULL`, default `2500` | Default daily water goal in ml |
| `timezone` | `String(64)` | `NOT NULL` | Valid IANA timezone (e.g., `America/New_York`) |
| `reminder_enabled` | `Boolean` | `NOT NULL`, default `false` | Reminders off by default |
| `reminder_start` | `Time` | `NOT NULL`, default `08:00:00` | Local reminder window start |
| `reminder_end` | `Time` | `NOT NULL`, default `22:00:00` | Local reminder window end |
| `reminder_interval_min` | `Integer` | `NOT NULL`, default `120` | Reminder interval in minutes |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, UTC `now()` | Stored in UTC |
