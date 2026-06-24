use axum::{
    extract::{Path, Query, State},
    routing::{delete, get},
    Json, Router,
};
use serde::Deserialize;
use serde_json::json;
use std::sync::Arc;

use crate::auth::AuthenticatedUser;
use crate::AppState;

#[derive(Deserialize)]
pub struct ListUsersQuery {
    page: Option<i64>,
    per_page: Option<i64>,
}

async fn list_users(
    State(state): State<Arc<AppState>>,
    user: AuthenticatedUser,
    Query(q): Query<ListUsersQuery>,
) -> Result<Json<serde_json::Value>, (axum::http::StatusCode, Json<serde_json::Value>)> {
    if user.role != "admin" {
        return Err((
            axum::http::StatusCode::FORBIDDEN,
            Json(json!({"error": "Admin access required"})),
        ));
    }

    let page = q.page.unwrap_or(1).max(1);
    let per_page = q.per_page.unwrap_or(20).min(100);
    let offset = (page - 1) * per_page;

    let rows = sqlx::query_as::<_, (String, String, String, String, Option<String>, bool, String)>(
        "SELECT id, username, email, role, avatar, is_active, created_at FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?",
    )
    .bind(per_page)
    .bind(offset)
    .fetch_all(&state.db)
    .await
    .map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    let users: Vec<serde_json::Value> = rows
        .into_iter()
        .map(|(id, username, email, role, avatar, is_active, created_at)| {
            json!({
                "id": id,
                "username": username,
                "email": email,
                "role": role,
                "avatar": avatar,
                "is_active": is_active,
                "created_at": created_at
            })
        })
        .collect();

    let total: (i64,) = sqlx::query_as("SELECT COUNT(*) FROM users")
        .fetch_one(&state.db)
        .await
        .unwrap_or((0,));

    Ok(Json(json!({
        "users": users,
        "total": total.0,
        "page": page,
        "per_page": per_page
    })))
}

async fn delete_user(
    State(state): State<Arc<AppState>>,
    user: AuthenticatedUser,
    Path(user_id): Path<String>,
) -> Result<Json<serde_json::Value>, (axum::http::StatusCode, Json<serde_json::Value>)> {
    if user.role != "admin" {
        return Err((
            axum::http::StatusCode::FORBIDDEN,
            Json(json!({"error": "Admin access required"})),
        ));
    }

    sqlx::query("DELETE FROM users WHERE id = ? AND role != 'admin'")
        .bind(&user_id)
        .execute(&state.db)
        .await
        .map_err(|e| {
            (
                axum::http::StatusCode::INTERNAL_SERVER_ERROR,
                Json(json!({"error": e.to_string()})),
            )
        })?;

    Ok(Json(json!({"success": true})))
}

pub fn routes() -> Router<Arc<AppState>> {
    Router::new()
        .route("/users", get(list_users))
        .route("/users/:id", delete(delete_user))
}
