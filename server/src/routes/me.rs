use axum::{extract::State, Json, Router};
use serde_json::json;
use std::sync::Arc;

use crate::auth::AuthenticatedUser;
use crate::AppState;

async fn get_profile(
    State(state): State<Arc<AppState>>,
    user: AuthenticatedUser,
) -> Result<Json<serde_json::Value>, (axum::http::StatusCode, Json<serde_json::Value>)> {
    let row = sqlx::query_as::<_, (String, String, String, String, Option<String>, bool, String)>(
        "SELECT id, username, email, role, avatar, is_active, created_at FROM users WHERE id = ?",
    )
    .bind(&user.user_id)
    .fetch_optional(&state.db)
    .await
    .map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    match row {
        Some((id, username, email, role, avatar, is_active, created_at)) => {
            Ok(Json(json!({
                "id": id,
                "username": username,
                "email": email,
                "role": role,
                "avatar": avatar,
                "is_active": is_active,
                "created_at": created_at
            })))
        }
        None => Err((
            axum::http::StatusCode::NOT_FOUND,
            Json(json!({"error": "User not found"})),
        )),
    }
}

pub fn routes() -> Router<Arc<AppState>> {
    Router::new().route("/", axum::routing::get(get_profile))
}
