# API Contracts: Google Sign-In and Current User Profile

All error responses return consistent JSON:
```json
{
  "detail": "<short message>"
}
```

## `POST /auth/google`

Unauthenticated. Verifies Google ID token, finds or creates user, and returns a 30-day session token.

**Request Body** (`GoogleAuthRequest`):
```json
{
  "id_token": "<google-id-token>",
  "timezone": "America/New_York"
}
```
- `id_token`: non-empty string
- `timezone`: non-empty valid IANA timezone string (`zoneinfo.ZoneInfo` check -> `422` if invalid)

**Responses**:
- `200 OK` (`TokenResponse`):
  ```json
  {
    "access_token": "<jwt-hs256-30d>",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "name": "Alex",
      "email": "alex@example.com",
      "daily_goal_ml": 2500,
      "timezone": "America/New_York",
      "reminder_enabled": false,
      "reminder_start": "08:00:00",
      "reminder_end": "22:00:00",
      "reminder_interval_min": 120,
      "created_at": "2026-12-02T12:00:00Z"
    }
  }
  ```
- `401 Unauthorized`: Invalid, expired, or unverified Google ID token.
- `422 Unprocessable Entity`: Missing fields or invalid IANA timezone.

## `GET /me`

Authenticated (`Authorization: Bearer <access_token>`). Returns the current user's profile.

**Responses**:
- `200 OK` (`UserResponse`): Same `user` object fields as above.
- `401 Unauthorized`: Missing, malformed, invalid, or expired session token, or user not found.
