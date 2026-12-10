# Feature Specification: Google Sign-In and Current User Profile

**Feature Branch**: `001-google-auth-profile`

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "Feature: Google sign-in and current user profile for Sip, a water tracking app. Follow the project constitution."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - First-Time Google Sign-In (Priority: P1)

A new user taps "Continue with Google" on the welcome screen. Their device sends their Google identity token and current device timezone to the backend. The system verifies the token with Google, automatically creates their account using their Google name and email with default hydration and reminder settings, and returns a 30-day session token so they stay signed in on their phone.

**Why this priority**: Without sign-in and account creation, no personalized hydration tracking or profile features can work.

**Independent Test**: Submit a valid Google identity token for an email not yet in the system along with a valid timezone; verify a new user record is created with all default values and a valid 30-day session token is returned.

**Acceptance Scenarios**:

1. **Given** a new user with a valid Google identity token and a valid IANA timezone (e.g., `America/New_York`), **When** they sign in with Google, **Then** a new user account is created with their Google name, email, `daily_goal_ml` = `2500`, `timezone` = submitted timezone, `reminder_enabled` = `false`, `reminder_start` = `08:00`, `reminder_end` = `22:00`, `reminder_interval_min` = `120`, and a 30-day session token is returned.
2. **Given** an invalid or expired Google identity token, **When** a sign-in attempt is made, **Then** the request is rejected with status `401` and a short error message, and no user record is created.
3. **Given** a valid Google identity token and an invalid timezone value (e.g., `Not/A_Timezone`), **When** a sign-in attempt is made, **Then** the request is rejected with status `422` and a short error message, and no user record is created.

---

### User Story 2 - Returning User Cross-Device Sign-In (Priority: P1)

A returning user signs in with Google on the same phone or a new device using the same Google account. The system recognizes them by their verified Google email address, reuses their existing account without creating a duplicate, and issues a fresh 30-day session token.

**Why this priority**: Users must be recognized as the same person across devices and never get duplicate accounts.

**Independent Test**: Sign in twice with the same Google email (including with a different device timezone on the second sign-in) and verify only one user record exists and the existing user's data is preserved.

**Acceptance Scenarios**:

1. **Given** an existing user with email `alex@example.com`, **When** they sign in again with a valid Google identity token for `alex@example.com`, **Then** the existing user account is returned, no duplicate user record is created, and a new 30-day session token is issued.

---

### User Story 3 - Retrieve Current User Profile (Priority: P2)

Once signed in, the app requests the current user's profile so it can display their name, email, daily water goal, timezone, and reminder preferences. Only the authenticated user's own profile is ever returned.

**Why this priority**: The app needs to load the signed-in user's settings and identity on launch and after sign-in.

**Independent Test**: Request the current user profile using a valid session token and verify only that user's profile fields are returned; request without a token or with an invalid/expired token and verify `401` is returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user with a valid session token, **When** the app requests their current profile, **Then** the system returns that user's `id`, `name`, `email`, `daily_goal_ml`, `timezone`, `reminder_enabled`, `reminder_start`, `reminder_end`, `reminder_interval_min`, and `created_at`.
2. **Given** a missing, malformed, invalid, or expired session token, **When** the app requests the current profile, **Then** the system rejects the request with status `401` and a short error message.
3. **Given** two different users A and B, **When** user A requests their current profile using user A's session token, **Then** only user A's data is returned and user A can never access user B's data.

---

### Edge Cases

- **Missing or empty Google name**: If the verified Google token lacks a `name` claim, fall back to the local part of the email address (or a non-empty display string) so account creation succeeds without failing on a missing display name.
- **Unverified Google email**: If the Google token indicates the email is not verified or has no email claim, reject sign-in with `401` and a short error message.
- **Email casing differences**: Normalize email comparison/storage (e.g., lowercase) so `Alex@Example.com` and `alex@example.com` map to the same user.
- **Expired session token**: A session token older than 30 days is rejected with `401` on protected profile requests.
- **Missing or blank timezone on sign-in**: Rejected with `422` validation error.
- **Returning user with updated device timezone**: Existing user's stored settings (including their stored timezone and daily goal) are preserved on returning sign-in rather than overwritten by sign-in defaults.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept a Google identity token and a device timezone for sign-in, verify the Google identity token with Google on the backend, and never trust unverified client claims.
- **FR-002**: System MUST reject sign-in requests with an invalid, expired, or unverified Google identity token using status `401` and a consistent JSON error containing a short message, without creating a user record.
- **FR-003**: System MUST validate that the submitted device timezone is a valid IANA timezone identifier and reject invalid or missing values with status `422` and a consistent JSON error.
- **FR-004**: On first-time sign-in (email not yet registered), System MUST automatically create a new user with the Google name and email and apply default settings: `daily_goal_ml` = `2500`, `timezone` = submitted device timezone, `reminder_enabled` = `false`, `reminder_start` = `08:00`, `reminder_end` = `22:00`, `reminder_interval_min` = `120`.
- **FR-005**: On returning sign-in (email already registered), System MUST locate and return the existing user by email without creating a duplicate record or overwriting their existing settings.
- **FR-006**: On successful sign-in, System MUST issue a session token valid for 30 days.
- **FR-007**: System MUST provide a protected current-profile retrieval capability that requires a valid, non-expired session token and returns the authenticated user's profile (`id`, `name`, `email`, `daily_goal_ml`, `timezone`, `reminder_enabled`, `reminder_start`, `reminder_end`, `reminder_interval_min`, `created_at`).
- **FR-008**: System MUST reject any protected profile request with a missing, malformed, invalid, or expired session token using status `401` and a consistent JSON error.
- **FR-009**: System MUST enforce strict user isolation so an authenticated user can only read their own profile data and can never access another user's data.
- **FR-010**: System MUST store all timestamps in UTC, keep all secrets in environment variables (with an example template), and never log personal user data or secrets.

### Key Entities *(include if feature involves data)*

- **User**: Represents a registered Sip user recognized across devices by their unique email address. Attributes: unique identifier (`id`), display name (`name`), unique email address (`email`), daily hydration target in milliliters (`daily_goal_ml`, default `2500`), IANA timezone (`timezone`), reminder toggle (`reminder_enabled`, default `false`), reminder window start time (`reminder_start`, default `08:00`), reminder window end time (`reminder_end`, default `22:00`), reminder interval in minutes (`reminder_interval_min`, default `120`), and UTC creation timestamp (`created_at`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of valid first-time Google sign-in requests create exactly one user record with all specified defaults and return a 30-day session token.
- **SC-002**: 100% of returning Google sign-in requests for an existing email reuse the existing user record (zero duplicate user rows created).
- **SC-003**: 100% of invalid/expired Google token attempts and missing/invalid/expired session token requests are rejected with `401` and a consistent JSON error without leaking internal details.
- **SC-004**: 100% of invalid timezone inputs during sign-in are rejected with `422`.
- **SC-005**: Automated tests verify the primary success path and primary failure path for authentication and profile retrieval, including 30-day token expiration and user data isolation.

## Scope Boundaries

### In Scope
- Backend project skeleton required for this feature (application entry point, database connection, schema migration setup, environment-based configuration, and test setup).
- `users` table schema and initial migration.
- Google sign-in endpoint (`POST /auth/google`) and current user profile endpoint (`GET /me`).

### Out of Scope
- Updating user goal, timezone, or reminder settings (`PATCH /me`).
- Sign-out screen behavior, push subscriptions, and water logging.
- Any other login method, refresh tokens, user roles, or admin users.
- Any frontend implementation.

## Assumptions

- Timezones are validated against standard IANA timezone identifiers (e.g., `America/New_York`, `Asia/Kolkata`, `UTC`).
- Reminder window times (`reminder_start` `08:00`, `reminder_end` `22:00`) represent local wall-clock times in the user's stored timezone.
- Session tokens are stateless signed bearer tokens with a 30-day expiration, verified on every protected request without requiring a separate session table (per constitution: only `users`, `water_logs`, `push_subscriptions` tables exist).
- Returning sign-in preserves the existing user's stored `timezone` and `daily_goal_ml` rather than resetting them to sign-in defaults.
