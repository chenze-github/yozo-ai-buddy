mod auth;
mod db;
mod models;
mod routes;

use axum::Router;
use std::sync::Arc;
use tower_http::cors::CorsLayer;

#[derive(Clone)]
pub struct AppState {
    pub db: sqlx::SqlitePool,
    pub jwt_secret: String,
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt::init();

    // Database
    let database_url = std::env::var("DATABASE_URL")
        .unwrap_or_else(|_| "sqlite:./yozo-buddy.db".to_string());
    let db = db::init_pool(&database_url).await;

    // Run migrations
    db::run_migrations(&db).await;

    // JWT secret
    let jwt_secret = std::env::var("JWT_SECRET")
        .unwrap_or_else(|_| "yozo-ai-buddy-secret-key-2026".to_string());

    let state = Arc::new(AppState { db, jwt_secret });

    // Build router
    let app = Router::new()
        .nest("/api/auth", routes::auth::routes())
        .nest("/api/admin", routes::admin::routes())
        .nest("/api/me", routes::me::routes())
        .layer(CorsLayer::permissive())
        .with_state(state);

    let addr = "0.0.0.0:3000";
    tracing::info!("Server listening on {}", addr);

    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
