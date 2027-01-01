| Method | Path | Signed out | Without CSRF token | Another learner |
|---|---|---|---|---|
| GET | /health | 200 |  |  |
| GET | /health/ready | 200 |  |  |
| GET | /health/worker | 200 |  |  |
| GET | /api/v1/auth/csrf | 200 |  |  |
| POST | /api/v1/auth/register | 422 | 403 |  |
| POST | /api/v1/auth/login | 422 | 403 |  |
| POST | /api/v1/auth/logout | 204 | 403 |  |
| GET | /api/v1/auth/me | 401 |  |  |
| POST | /api/v1/auth/verify-email | 422 | 403 |  |
| POST | /api/v1/auth/request-verification | 401 | 403 |  |
| POST | /api/v1/auth/request-reset | 422 | 403 |  |
| POST | /api/v1/auth/reset-password | 422 | 403 |  |
| POST | /api/v1/auth/google/start | 200 | 403 |  |
| GET | /api/v1/auth/google/pending | 200 |  |  |
| POST | /api/v1/auth/google/signup | 422 | 403 |  |
| POST | /api/v1/auth/google/link | 422 | 403 |  |
| GET | /api/v1/me/settings | 401 |  |  |
| PATCH | /api/v1/me/settings | 401 | 403 |  |
| POST | /api/v1/me/onboarding | 401 | 403 |  |
| GET | /api/v1/me/consents | 401 |  |  |
| POST | /api/v1/me/consents | 401 | 403 |  |
| DELETE | /api/v1/me | 401 | 403 |  |
| PATCH | /api/v1/me/profile | 401 | 403 |  |
| POST | /api/v1/me/email | 401 | 403 |  |
| POST | /api/v1/auth/confirm-email-change | 422 | 403 |  |
| GET | /api/v1/me/second-step | 401 |  |  |
| POST | /api/v1/me/second-step/set-up | 401 | 403 |  |
| POST | /api/v1/me/second-step/turn-on | 401 | 403 |  |
| POST | /api/v1/me/second-step/give | 401 | 403 |  |
| POST | /api/v1/me/second-step/recovery-codes | 401 | 403 |  |
| POST | /api/v1/me/second-step/turn-off | 401 | 403 |  |
| POST | /api/v1/me/export | 401 | 403 |  |
| GET | /api/v1/me/exports | 401 |  |  |
| GET | /api/v1/me/exports/{export_id} | 401 |  | 404 |
| GET | /api/v1/me/exports/{export_id}/download | 401 |  | 404 |
| GET | /api/v1/me/sessions | 401 |  |  |
| DELETE | /api/v1/me/sessions/{session_id} | 401 | 403 |  |
| POST | /api/v1/me/sessions/sign-out | 401 | 403 |  |
| GET | /api/v1/admin/users | 401 |  | 403 |
| PATCH | /api/v1/admin/users/{user_id} | 401 | 403 | 403 |
| POST | /api/v1/admin/users/{user_id}/resend-verification | 401 | 403 | 403 |
| GET | /api/v1/admin/content/releases | 401 |  | 403 |
| POST | /api/v1/admin/content/releases/{release_id}/activate | 401 | 403 | 403 |
| GET | /api/v1/admin/content/releases/{release_id}/modules | 401 |  | 403 |
| GET | /api/v1/admin/content/releases/{release_id}/items | 401 |  | 403 |
| GET | /api/v1/admin/content/releases/{release_id}/modules/{module_id}/items/{item_id} | 401 |  | 403 |
| GET | /api/v1/admin/content/releases/{release_id}/problems | 401 |  | 403 |
| GET | /api/v1/admin/content/releases/{release_id}/problems/{problem_id} | 401 |  | 403 |
| GET | /api/v1/admin/clips | 401 |  | 403 |
| GET | /api/v1/admin/clips/filters | 401 |  | 403 |
| GET | /api/v1/admin/clips/export | 401 |  | 403 |
| PATCH | /api/v1/admin/clips/{asset_id} | 401 | 403 | 403 |
| GET | /api/v1/admin/clip-reports | 401 |  | 403 |
| PATCH | /api/v1/admin/clip-reports/{asset_id} | 401 | 403 | 403 |
| GET | /api/v1/admin/budget | 401 |  | 403 |
| GET | /api/v1/admin/overview | 401 |  | 403 |
| GET | /api/v1/admin/sessions/stats | 401 |  | 403 |
| GET | /api/v1/admin/disputes | 401 |  | 403 |
| PATCH | /api/v1/admin/disputes/{finding_id} | 401 | 403 | 403 |
| GET | /api/v1/admin/jobs | 401 |  | 403 |
| POST | /api/v1/admin/jobs/{job_id}/retry | 401 | 403 | 403 |
| POST | /api/v1/admin/jobs/{job_id}/cancel | 401 | 403 | 403 |
| GET | /api/v1/admin/flags | 401 |  | 403 |
| PATCH | /api/v1/admin/flags | 401 | 403 | 403 |
| GET | /api/v1/admin/audit | 401 |  | 403 |
| GET | /api/v1/modules | 200 |  |  |
| GET | /api/v1/modules/{module_id} | 200 |  |  |
| GET | /api/v1/modules/{module_id}/items | 200 |  |  |
| GET | /api/v1/modules/{module_id}/items/{item_id} | 200 |  |  |
| PUT | /api/v1/modules/{module_id}/items/{item_id}/bookmark | 401 | 403 |  |
| DELETE | /api/v1/modules/{module_id}/items/{item_id}/bookmark | 401 | 403 |  |
| GET | /api/v1/progress/modules | 401 |  |  |
| GET | /api/v1/search | 422 |  |  |
| GET | /api/v1/problems | 200 |  |  |
| GET | /api/v1/problems/{problem_id} | 200 |  |  |
| GET | /api/v1/problems/{problem_id}/rubric | 200 |  |  |
| GET | /api/v1/problems/{problem_id}/judge-bundle | 422 |  |  |
| GET | /api/v1/lessons | 200 |  |  |
| GET | /api/v1/lessons/{lesson_id} | 200 |  |  |
| POST | /api/v1/lessons/{lesson_id}/progress | 401 | 403 |  |
| GET | /api/v1/demos | 200 |  |  |
| GET | /api/v1/demos/{demo_id} | 404 |  |  |
| GET | /api/v1/questions/{item_id} | 200 |  |  |
| GET | /api/v1/question-sets | 401 |  |  |
| GET | /api/v1/drills/{module_id}/{ref} | 404 |  |  |
| GET | /api/v1/drill-sets | 401 |  |  |
| POST | /api/v1/modules/{module_id}/items/{item_id}/attempts | 401 | 403 |  |
| GET | /api/v1/modules/{module_id}/items/{item_id}/attempts | 401 |  |  |
| GET | /api/v1/attempts/{attempt_id} | 401 |  | 404 |
| GET | /api/v1/audio/{asset_id} | 403 |  |  |
| POST | /api/v1/audio/{asset_id}/report | 401 | 403 |  |
| POST | /api/v1/sessions | 401 | 403 |  |
| GET | /api/v1/sessions | 401 |  |  |
| GET | /api/v1/sessions/{session_id} | 401 |  | 404 |
| DELETE | /api/v1/sessions/{session_id} | 401 | 403 | 404 |
| POST | /api/v1/sessions/{session_id}/events | 401 | 403 | 404 |
| GET | /api/v1/sessions/{session_id}/events | 401 |  | 404 |
| POST | /api/v1/sessions/{session_id}/finish | 401 | 403 | 404 |
| POST | /api/v1/recordings | 401 | 403 |  |
| PUT | /api/v1/recordings/{recording_id}/chunks/{idx} | 401 | 403 | 422 |
| POST | /api/v1/recordings/{recording_id}/finalize | 401 | 403 | 422 |
| GET | /api/v1/recordings/usage | 401 |  |  |
| GET | /api/v1/recordings/{recording_id} | 401 |  | 404 |
| DELETE | /api/v1/recordings/{recording_id} | 401 | 403 | 404 |
| GET | /api/v1/recordings/{recording_id}/audio | 401 |  | 404 |
| GET | /api/v1/sessions/{session_id}/recordings | 401 |  | 404 |
| POST | /api/v1/recordings/{recording_id}/transcribe | 401 | 403 | 404 |
| GET | /api/v1/recordings/{recording_id}/transcript | 401 |  | 404 |
| PATCH | /api/v1/transcript-segments/{segment_id} | 401 | 403 |  |
| GET | /api/v1/sessions/{session_id}/interview | 401 |  | 404 |
| POST | /api/v1/sessions/{session_id}/interview/listen | 401 | 403 | 422 |
| POST | /api/v1/sessions/{session_id}/evaluate | 401 | 403 | 404 |
| GET | /api/v1/sessions/{session_id}/review | 401 |  | 404 |
| POST | /api/v1/findings/{finding_id}/dispute | 401 | 403 |  |
| GET | /api/v1/dashboard/summary | 401 |  |  |
| GET | /api/v1/dashboard/activity | 401 |  |  |
| GET | /api/v1/dashboard/skills | 401 |  |  |
| GET | /api/v1/dashboard/review-queue | 401 |  |  |
| GET | /api/v1/dashboard/recommendations | 401 |  |  |
| GET | /api/v1/me/plan | 401 |  |  |
| PUT | /api/v1/me/plan | 401 | 403 |  |
| DELETE | /api/v1/me/plan | 401 | 403 |  |
| PUT | /api/v1/me/plan/tasks/{task} | 401 | 403 |  |
