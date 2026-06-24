use sqlx::SqlitePool;

pub async fn init_pool(database_url: &str) -> SqlitePool {
    SqlitePool::connect(database_url)
        .await
        .expect("Failed to connect to database")
}

pub async fn run_migrations(pool: &SqlitePool) {
    let sql = include_str!("../migrations/001_init.sql");
    sqlx::query(sql)
        .execute(pool)
        .await
        .expect("Failed to run migrations");
    tracing::info!("Database migrations completed");
}
