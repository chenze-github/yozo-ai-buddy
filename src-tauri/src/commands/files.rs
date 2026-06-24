use serde::Serialize;
use std::path::Path;
use tauri::command;

#[derive(Serialize)]
pub struct FileInfo {
    pub name: String,
    pub path: String,
    pub is_dir: bool,
    pub size: u64,
    pub modified: String,
}

/// List files in a directory
#[command]
pub fn list_directory(path_str: String) -> Result<Vec<FileInfo>, String> {
    let path = Path::new(&path_str);
    if !path.is_dir() {
        return Err(format!("Not a directory: {}", path_str));
    }

    let mut entries = Vec::new();
    let dir = std::fs::read_dir(path).map_err(|e| e.to_string())?;

    for entry in dir {
        let entry = entry.map_err(|e| e.to_string())?;
        let meta = entry.metadata().map_err(|e| e.to_string())?;

        use chrono::DateTime;
        let modified = meta
            .modified()
            .ok()
            .map(|t| {
                let dt: DateTime<chrono::Local> = t.into();
                dt.format("%Y-%m-%d %H:%M:%S").to_string()
            })
            .unwrap_or_default();

        entries.push(FileInfo {
            name: entry.file_name().to_string_lossy().to_string(),
            path: entry.path().to_string_lossy().to_string(),
            is_dir: meta.is_dir(),
            size: meta.len(),
            modified,
        });
    }

    entries.sort_by(|a, b| {
        if a.is_dir != b.is_dir {
            b.is_dir.cmp(&a.is_dir)
        } else {
            a.name.cmp(&b.name)
        }
    });

    Ok(entries)
}

/// Read file content as text
#[command]
pub fn read_text_file(path_str: String) -> Result<String, String> {
    let path = Path::new(&path_str);
    std::fs::read_to_string(path).map_err(|e| e.to_string())
}

/// Read file as raw bytes (for images)
#[command]
pub fn read_file_bytes(path_str: String) -> Result<Vec<u8>, String> {
    let path = Path::new(&path_str);
    std::fs::read(path).map_err(|e| e.to_string())
}

/// Write text content to file
#[command]
pub fn write_text_file(path_str: String, content: String) -> Result<(), String> {
    let path = Path::new(&path_str);
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    std::fs::write(path, &content).map_err(|e| e.to_string())
}

/// Search files by name pattern (case-insensitive, max depth 3)
#[command]
pub fn search_files(root: String, pattern: String) -> Result<Vec<FileInfo>, String> {
    let mut results = Vec::new();
    let root_path = Path::new(&root);
    if !root_path.is_dir() {
        return Err(format!("Not a directory: {}", root));
    }

    let mut stack = vec![(root_path.to_path_buf(), 0u32)];

    while let Some((dir, depth)) = stack.pop() {
        if depth > 3 {
            continue;
        }

        let read_dir = match std::fs::read_dir(&dir) {
            Ok(d) => d,
            Err(_) => continue,
        };

        for entry in read_dir {
            let entry = match entry {
                Ok(e) => e,
                Err(_) => continue,
            };

            let name = entry.file_name().to_string_lossy().to_string();
            if name.to_lowercase().contains(&pattern.to_lowercase()) {
                if let Ok(meta) = entry.metadata() {
                    use chrono::DateTime;
                    let modified = meta
                        .modified()
                        .ok()
                        .map(|t| {
                            let dt: DateTime<chrono::Local> = t.into();
                            dt.format("%Y-%m-%d %H:%M:%S").to_string()
                        })
                        .unwrap_or_default();

                    results.push(FileInfo {
                        name,
                        path: entry.path().to_string_lossy().to_string(),
                        is_dir: meta.is_dir(),
                        size: meta.len(),
                        modified,
                    });
                }
            }

            if entry.path().is_dir() {
                stack.push((entry.path(), depth + 1));
            }
        }
    }

    Ok(results)
}

/// Create a directory (and all parent directories)
#[command]
pub fn create_directory(path_str: String) -> Result<(), String> {
    std::fs::create_dir_all(Path::new(&path_str)).map_err(|e| format!("创建目录失败 '{}': {}", path_str, e))
}
