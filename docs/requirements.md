# Phase 1 Requirements

## Functional Requirements

1. The backend shall expose application information, health, project information, dataset catalogue, and implementation status as JSON.
2. The frontend shall provide navigation for all eight required pages.
3. The dashboard shall report the backend status, coverage, module development state, and dataset readiness.
4. Unimplemented analytical modules shall display an explicit future-phase status.
5. The frontend shall handle loading, API errors, and unavailable backend states.
6. Configuration shall come from environment variables.
7. Production CORS origins shall be configurable.

## Non-Functional Requirements

- The system shall keep frontend and backend independently deployable.
- The backend shall use modular routes and centralized error handling.
- The frontend shall be responsive and reusable.
- No credentials shall be stored in source code.
- Raw and large datasets shall be excluded from Git.
- Phase 1 shall not download datasets or train models.
- API responses shall be valid JSON.
- Production deployment configuration shall be prepared but not claimed complete until deployed and verified.

## Phase 1 Scope Boundaries

The following are explicitly excluded: data acquisition, preprocessing, satellite flood labels, machine-learning training, predictions, synthetic observations, and production database integration.
