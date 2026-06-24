use axum::{extract::State, routing::post, Json, Router};
use bcrypt::{hash, verify, DEFAULT_COST};
use chrono::Utc;
use jsonwebtoken::{encode, EncodingKey, Header};
use serde_json::json;
use std::sync::Arc;
use uuid::Uuid;

use crate::models::*;
use crate::AppState;

async fn login(
    State(state): State<Arc<AppState>>,
    Json(req): Json<LoginRequest>,
) -> Result<Json<AuthResponse>, (axum::http::StatusCode, Json<serde_json::Value>)> {
    let user = sqlx::query_as::<_, User>(
        "SELECT * FROM users WHERE username = ? AND is_active = 1",
    )
    .bind(&req.username)
    .fetch_optional(&state.db)
    .await
    .map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    let user = user.ok_or((
        axum::http::StatusCode::UNAUTHORIZED,
        Json(json!({"error": "Invalid username or password"})),
    ))?;

    let valid = verify(&req.password, &user.password_hash).unwrap_or(false);
    if !valid {
        return Err((
            axum::http::StatusCode::UNAUTHORIZED,
            Json(json!({"error": "Invalid username or password"})),
        ));
    }

    let exp = (Utc::now().timestamp() + 86400 * 7) as usize;
    let claims = Claims {
        sub: user.id.clone(),
        role: user.role.clone(),
        exp,
    };

    let token = encode(
        &Header::default(),
        &claims,
        &EncodingKey::from_secret(state.jwt_secret.as_bytes()),
    )
    .map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    Ok(Json(AuthResponse {
        token,
        user: user.into(),
    }))
}

async fn register(
    State(state): State<Arc<AppState>>,
    Json(req): Json<RegisterRequest>,
) -> Result<Json<AuthResponse>, (axum::http::StatusCode, Json<serde_json::Value>)> {
    if req.username.len() < 3 {
        return Err((
            axum::http::StatusCode::BAD_REQUEST,
            Json(json!({"error": "Username must be at least 3 characters"})),
        ));
    }

    let id = Uuid::new_v4().to_string();
    let password_hash = hash(&req.password, DEFAULT_COST).map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    let result = sqlx::query(
        "INSERT INTO users (id, username, email, password_hash) VALUES (?, ?, ?, ?)",
    )
    .bind(&id)
    .bind(&req.username)
    .bind(&req.email)
    .bind(&password_hash)
    .execute(&state.db)
    .await;

    if let Err(e) = result {
        let msg = if e.to_string().contains("UNIQUE") {
            "Username or email already exists"
        } else {
            "Registration failed"
        };
        return Err((
            axum::http::StatusCode::CONFLICT,
            Json(json!({"error": msg})),
        ));
    }

    let user = User {
        id,
        username: req.username,
        email: req.email,
        password_hash,
        role: "user".to_string(),
        avatar: None,
        is_active: true,
        created_at: Utc::now().format("%Y-%m-%d %H:%M:%S").to_string(),
        updated_at: Utc::now().format("%Y-%m-%d %H:%M:%S").to_string(),
    };

    let exp = (Utc::now().timestamp() + 86400 * 7) as usize;
    let claims = Claims {
        sub: user.id.clone(),
        role: user.role.clone(),
        exp,
    };

    let token = encode(
        &Header::default(),
        &claims,
        &EncodingKey::from_secret(state.jwt_secret.as_bytes()),
    )
    .map_err(|e| {
        (
            axum::http::StatusCode::INTERNAL_SERVER_ERROR,
            Json(json!({"error": e.to_string()})),
        )
    })?;

    Ok(Json(AuthResponse {
        token,
        user: user.into(),
    }))
}

pub fn routes() -> Router<Arc<AppState>> {
    Router::new()
        .route("/login", post(login))
        .route("/register", post(register))
}
