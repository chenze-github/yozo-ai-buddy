use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::Mutex;
use std::process::{Child, Command, Stdio};
use tauri::{command, AppHandle, Emitter};

// ---------- Types ----------

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LocalModel {
    pub id: String,
    pub name: String,
    pub path: String,
    pub size_mb: u64,
    pub downloaded: bool,
    pub url: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DownloadProgress {
    pub model_id: String,
    pub downloaded: u64,
    pub total: u64,
    pub speed: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ServerStatus {
    pub running: bool,
    pub model: String,
    pub port: u16,
    pub pid: u32,
}

// ---------- Static state ----------

static LLAMACPP_PROCESS: Mutex<Option<Child>> = Mutex::new(None);

// ---------- Preset models for download ----------

pub fn preset_models() -> Vec<LocalModel> {
    vec![
        LocalModel {
            id: "qwen2.5-1.5b-instruct-q4".into(),
            name: "Qwen2.5-1.5B-Instruct (Q4_K_M, ~1GB)".into(),
            path: String::new(),
            size_mb: 0,
            downloaded: false,
            url: "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf".into(),
        },
        LocalModel {
            id: "qwen2.5-7b-instruct-q4".into(),
            name: "Qwen2.5-7B-Instruct (Q4_K_M, ~4.5GB)".into(),
            path: String::new(),
            size_mb: 0,
            downloaded: false,
            url: "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/main/qwen2.5-7b-instruct-q4_k_m.gguf".into(),
        },
        LocalModel {
            id: "llama-3.2-3b-instruct-q4".into(),
            name: "Llama 3.2-3B-Instruct (Q4_K_M, ~2GB)".into(),
            path: String::new(),
            size_mb: 0,
            downloaded: false,
            url: "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf".into(),
        },
        LocalModel {
            id: "llama-3.2-1b-instruct-q4".into(),
            name: "Llama 3.2-1B-Instruct (Q4_K_M, ~700MB)".into(),
            path: String::new(),
            size_mb: 0,
            downloaded: false,
            url: "https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf".into(),
        },
    ]
}

// ---------- Commands ----------

/// Scan a directory for downloaded GGUF model files
#[command]
pub fn list_local_models(models_dir: String) -> Result<Vec<LocalModel>, String> {
    let dir = PathBuf::from(&models_dir);
    if !dir.exists() {
        std::fs::create_dir_all(&dir).map_err(|e| format!("Cannot create models dir: {}", e))?;
        return Ok(preset_models());
    }

    let mut models = preset_models();
    let mut found: HashMap<String, LocalModel> = HashMap::new();

    // Scan for .gguf files
    if let Ok(entries) = std::fs::read_dir(&dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().map(|e| e == "gguf").unwrap_or(false) {
                let fname = path.file_stem()
                    .and_then(|s| s.to_str())
                    .unwrap_or("unknown")
                    .to_string();
                let metadata = std::fs::metadata(&path).ok();
                let size = metadata.map(|m| m.len()).unwrap_or(0);
                let size_mb = size / (1024 * 1024);

                // Check if it matches a preset
                let matched = models.iter_mut().find(|m| {
                    path.to_string_lossy().to_lowercase().contains(&m.id.to_lowercase())
                });

                if let Some(model) = matched {
                    model.downloaded = true;
                    model.path = path.to_string_lossy().to_string();
                    model.size_mb = size_mb as u64;
                } else {
                    // Unknown model — add it
                    let custom = LocalModel {
                        id: fname.clone(),
                        name: fname,
                        path: path.to_string_lossy().to_string(),
                        size_mb: size_mb as u64,
                        downloaded: true,
                        url: String::new(),
                    };
                    found.insert(custom.id.clone(), custom);
                }
            }
        }
    }

    // Append unmatched custom models
    for (_, m) in found {
        if !models.iter().any(|e| e.id == m.id) {
            models.push(m);
        }
    }

    Ok(models)
}

/// Download a model from Hugging Face with progress events
#[command]
pub async fn download_model(
    url: String,
    dest_dir: String,
    model_id: String,
    app_handle: AppHandle,
) -> Result<String, String> {
    let dir = PathBuf::from(&dest_dir);
    std::fs::create_dir_all(&dir).map_err(|e| format!("Cannot create dir: {}", e))?;

    // Extract filename from URL or use model_id
    let default_name = format!("{}.gguf", model_id);
    let fname = url.rsplit('/').next().unwrap_or(&default_name);
    let dest_path = dir.join(fname);

    if dest_path.exists() {
        return Ok(dest_path.to_string_lossy().to_string());
    }

    let client = reqwest::Client::builder()
        .user_agent("yozo-ai-buddy/1.0")
        .build()
        .map_err(|e| format!("HTTP client: {}", e))?;

    let response = client.get(&url).send().await.map_err(|e| format!("Download request: {}", e))?;

    let total = response.content_length().unwrap_or(0);
    let mut downloaded: u64 = 0;
    let start_time = std::time::Instant::now();

    let mut file = std::fs::File::create(&dest_path)
        .map_err(|e| format!("Create file: {}", e))?;

    let mut stream = response.bytes_stream();

    use futures::StreamExt;
    while let Some(chunk) = stream.next().await {
        let chunk = chunk.map_err(|e| format!("Download chunk: {}", e))?;
        use std::io::Write;
        file.write_all(&chunk).map_err(|e| format!("Write file: {}", e))?;
        downloaded += chunk.len() as u64;

        // Emit progress every ~500ms or 10% increments
        if total > 0 {
            let elapsed = start_time.elapsed().as_secs_f64();
            let speed_mbps = if elapsed > 0.0 {
                (downloaded as f64 / (1024.0 * 1024.0)) / elapsed
            } else {
                0.0
            };
            let _ = app_handle.emit("model-download-progress", DownloadProgress {
                model_id: model_id.clone(),
                downloaded,
                total,
                speed: format!("{:.1} MB/s", speed_mbps),
            });
        }
    }

    Ok(dest_path.to_string_lossy().to_string())
}

/// Check if a file is a valid llama-server executable
#[command]
pub fn check_llamacpp_exe(path: String) -> Result<bool, String> {
    let p = PathBuf::from(&path);
    if !p.exists() {
        return Ok(false);
    }
    // Basic check: just see if it's an exe
    Ok(p.is_file())
}

/// Start the llama-server process
#[command]
pub fn start_llamacpp_server(
    exe_path: String,
    model_path: String,
    port: u16,
    app_handle: AppHandle,
) -> Result<String, String> {
    let mut proc = LLAMACPP_PROCESS.lock().map_err(|e| format!("Lock: {}", e))?;

    // Check if already running
    if let Some(ref mut child) = *proc {
        match child.try_wait() {
            Ok(Some(_)) => { /* exited, clear it */ *proc = None; }
            Ok(None) => {
                return Err("Llama.cpp server is already running".into());
            }
            Err(_) => { *proc = None; }
        }
    }

    let model_path_buf = PathBuf::from(&model_path);
    if !model_path_buf.exists() {
        return Err(format!("Model file not found: {}", model_path));
    }

    let exe_path_buf = PathBuf::from(&exe_path);
    if !exe_path_buf.exists() {
        return Err(format!("Executable not found: {}", exe_path));
    }

    let child = Command::new(&exe_path)
        .args([
            "--model", &model_path,
            "--port", &port.to_string(),
            "--n-gpu-layers", "0",       // CPU only by default
            "--ctx-size", "4096",
            "--batch-size", "512",
            "--embedding",
        ])
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("Failed to start llama-server: {}", e))?;

    let pid = child.id();
    *proc = Some(child);

    let _ = app_handle.emit("llamacpp-status", ServerStatus {
        running: true,
        model: model_path,
        port,
        pid,
    });

    Ok(format!("Llama.cpp server started on port {} (PID: {})", port, pid))
}

/// Stop the llama-server process
#[command]
pub fn stop_llamacpp_server(app_handle: AppHandle) -> Result<String, String> {
    let mut proc = LLAMACPP_PROCESS.lock().map_err(|e| format!("Lock: {}", e))?;

    if let Some(mut child) = proc.take() {
        // First try graceful shutdown
        let _ = child.kill();
        let _ = child.wait();
        let _ = app_handle.emit("llamacpp-status", ServerStatus {
            running: false,
            model: String::new(),
            port: 0,
            pid: 0,
        });
        Ok("Server stopped.".into())
    } else {
        Err("No server is running.".into())
    }
}

/// Get current server status
#[command]
pub fn get_llamacpp_status() -> Result<ServerStatus, String> {
    let mut proc = LLAMACPP_PROCESS.lock().map_err(|e| format!("Lock: {}", e))?;

    match proc.as_mut() {
        Some(ref mut child) => {
            match child.try_wait() {
                Ok(Some(_)) => {
                    *proc = None;
                    Ok(ServerStatus { running: false, model: String::new(), port: 0, pid: 0 })
                }
                Ok(None) => {
                    // Still running — infer info (we don't track model/port persistently beyond process)
                    Ok(ServerStatus { running: true, model: "unknown".into(), port: 8080, pid: child.id() })
                }
                Err(_) => {
                    *proc = None;
                    Ok(ServerStatus { running: false, model: String::new(), port: 0, pid: 0 })
                }
            }
        }
        None => Ok(ServerStatus { running: false, model: String::new(), port: 0, pid: 0 }),
    }
}
