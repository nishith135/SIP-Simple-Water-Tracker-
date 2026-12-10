Create the project constitution for "Sip", a mobile-first water tracking
web app (installable PWA). Backend: Python FastAPI. Frontend: React.
Database: PostgreSQL. These principles are mandatory for every spec,
plan, task and line of code.

1. SCOPE DISCIPLINE (highest priority)
- Build only what a written spec requires. No extra features, files,
  functions, classes, parameters, endpoints, config options or
  dependencies "for later".
- Every function, class and dependency must be used by a listed
  feature. If it is unused, delete it.
- Out of scope for v1: friends, leaderboards, AI-generated messages,
  wearables, unit conversion, multiple languages, dark mode, badges,
  shareable cards, weather-adjusted goals, other drinks, user-submitted
  facts.
- If a task seems to need something outside the spec, stop and ask
  instead of adding it.

2. BACKEND ARCHITECTURE
- Strict layers: routes -> services -> repositories -> models. Routes
  only parse requests and return responses, with no business logic.
  Services hold business rules. Repositories are the only code that
  talks to the database.
- One service, one job: AuthService, WaterLogService, StatsService,
  StreakService, FeedbackService, ReminderService, FactService.
- Services receive their dependencies through constructors (dependency
  injection). No global state, no hidden singletons.
- Use Pydantic schemas for all request and response bodies. Never
  return database models directly.
- Follow OOP fundamentals: single responsibility, small classes,
  clear names, no duplicated logic.

3. DATABASE
- PostgreSQL only. All schema changes go through Alembic migrations.
  Never edit the database by hand.
- Tables: users, water_logs, push_subscriptions. Foreign keys are
  required, with ON DELETE CASCADE from users.
- Index water_logs on (user_id, logged_at).
- Store all timestamps in UTC. Store each user's timezone and convert
  when calculating "today" and calendar days.
- Daily totals are calculated from water_logs. There is no totals
  table. Water facts live in a JSON file, not the database.

4. PRODUCT RULES THAT CODE MUST FOLLOW
- Log amount must be between 50 and 2000 ml. Reject anything else.
- Streak: a day counts when the goal is reached. One missed day is
  forgiven (streak holds but does not grow). Two missed days in a row
  reset it to 0. Calculated from logs.
- Feedback messages come from plain rules (percent of goal and time of
  day) in FeedbackService. No AI.
- Smart reminders are sent only inside the user's reminder window and
  at their interval. Skip a reminder if the user logged water in the
  last 60 minutes or has already reached the goal.
- Notification permission is never requested on first open. It is
  requested only after the user taps "Enable reminders".

5. API RULES
- REST with consistent JSON errors (status code plus a short message).
- All endpoints require authentication except POST /auth/google and
  GET /facts/random.
- POST /reminders/run is not a user endpoint. It requires a secret
  key from environment variables.
- A user can only read and change their own data.

6. SECURITY AND PRIVACY
- Verify Google ID tokens on the backend. Never trust the frontend.
- Secrets live in environment variables only, never in code or
  git. Provide a .env.example.
- Store only what the PRD lists. Do not log personal data.

7. FRONTEND
- React with separate folders: pages, components, hooks, api.
- Components never call the API directly. They use hooks, and hooks
  use the api client.
- Mobile-first, designed for a 390px wide screen, thumb-friendly.
- Follow the approved Stitch designs for layout, colors, spacing and
  corner radius. Do not redesign screens.
- Handle loading, empty and error states on every screen.
- Handle the four notification states: not asked, allowed, denied,
  unsupported.

8. TESTING
- Every service has tests for its main case and its main failure case.
- Rules in section 4 each have a test, including streak edge cases
  and timezone day boundaries.
- Nothing merges with failing tests.

9. CODE QUALITY
- Type hints on all Python functions. Functions do one thing and stay
  short.
- Meaningful names. Comments only where the reason is not obvious.
- No dead code, no commented-out code, no TODO left behind.
- Format and lint with ruff (Python) and eslint plus prettier
  (frontend). Fix all warnings before merge.

10. WORKFLOW
- One branch per feature, one pull request per branch.
- Every PR gets a CodeRabbit review. Resolve every CodeRabbit comment
  or reply with a reason before merging.
- Commits are small and describe what changed.
- Work follows Spec Kit order: specify, plan, tasks, implement.
  Implement only the tasks listed.

11. DEFINITION OF DONE
- A feature is done when its spec is met, its tests pass, lint is
  clean, there is no unused code, and its PR is approved.
- The v1 product is done when a user can sign in, shuffle a fact on
  the welcome screen, log water including a custom amount, see the
  streak and goal celebration, see the calendar update, receive a
  smart reminder on the installed home-screen app, and see the
  install guide as a new user.