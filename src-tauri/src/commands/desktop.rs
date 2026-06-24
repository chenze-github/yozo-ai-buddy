use serde::Serialize;
use std::path::PathBuf;
use std::process::Command;
use tauri::command;

#[derive(Serialize)]
pub struct WindowInfo {
    pub title: String,
    pub process_id: u32,
}

/// Get the Windows desktop folder path
#[command]
pub fn get_desktop_path() -> Result<String, String> {
    // Try environment variable first
    if let Ok(profile) = std::env::var("USERPROFILE") {
        let path = PathBuf::from(&profile).join("Desktop");
        if path.exists() {
            return Ok(path.to_string_lossy().to_string());
        }
    }
    // Fallback: PowerShell
    let output = Command::new("powershell")
        .args([
            "-NoProfile",
            "-Command",
            "[Environment]::GetFolderPath('Desktop')",
        ])
        .output()
        .map_err(|e| format!("Failed: {}", e))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    let path = stdout.trim().to_string();
    if !path.is_empty() {
        return Ok(path);
    }
    Err("Could not determine desktop path".to_string())
}

/// List open windows (Windows via PowerShell)
#[command]
pub fn list_windows() -> Result<Vec<WindowInfo>, String> {
    let output = Command::new("powershell")
        .args([
            "-NoProfile",
            "-Command",
            "Get-Process | Where-Object { $_.MainWindowTitle -ne '' } | \
             Select-Object Id, @{N='Title';E={$_.MainWindowTitle}} | \
             ConvertTo-Json -Compress",
        ])
        .output()
        .map_err(|e| format!("Failed to run PowerShell: {}", e))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    let trimmed = stdout.trim();
    if trimmed.is_empty() {
        return Ok(vec![]);
    }

    // PowerShell may return a single object (not array) when only one window
    if trimmed.starts_with('{') {
        let item: WindowInfoRaw = serde_json::from_str(trimmed).map_err(|e| format!("Parse: {}", e))?;
        return Ok(vec![WindowInfo {
            title: item.title,
            process_id: item.id,
        }]);
    }

    let windows: Vec<WindowInfoRaw> =
        serde_json::from_str(trimmed).map_err(|e| format!("Parse: {}", e))?;

    Ok(windows
        .into_iter()
        .map(|w| WindowInfo {
            title: w.title,
            process_id: w.id,
        })
        .collect())
}

#[derive(serde::Deserialize)]
struct WindowInfoRaw {
    id: u32,
    title: String,
}

/// Focus a window by title substring using PowerShell
#[command]
pub fn focus_window(title_substring: String) -> Result<bool, String> {
    let script = format!(
        r#"$w = Get-Process | Where-Object {{ $_.MainWindowTitle -like '*{title}*' }} | Select-Object -First 1; if ($w) {{ $h = $w.MainWindowHandle; Add-Type -Name W -Namespace U -MemberDefinition '[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr hWnd);'; [U.W]::SetForegroundWindow($h) | Out-Null; return $true }} else {{ return $false }}"#,
        title = title_substring
    );

    let output = Command::new("powershell")
        .args(["-NoProfile", "-Command", &script])
        .output()
        .map_err(|e| format!("Failed: {}", e))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    Ok(stdout.contains("True"))
}

/// Open an application or file
#[command]
pub fn open_path(path: String) -> Result<(), String> {
    open::that(&path).map_err(|e| format!("Failed to open '{}': {}", path, e))
}

/// Take a screenshot using PowerShell
#[command]
pub fn take_screenshot() -> Result<String, String> {
    let timestamp = chrono::Local::now().format("%Y%m%d_%H%M%S").to_string();
    let filename = format!("screenshot_{}.png", timestamp);
    let output_path = std::env::temp_dir().join(&filename);

    // Use PowerShell to capture screen
    let ps_path = output_path.to_string_lossy().replace('\\', "\\\\");
    let script = format!(
        r#"
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$bounds = [Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object Drawing.Bitmap $bounds.Width, $bounds.Height
$g = [Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Location, [Drawing.Point]::Empty, $bounds.Size)
$bmp.Save('{}')
$g.Dispose()
$bmp.Dispose()
"#,
        ps_path
    );

    let output = Command::new("powershell")
        .args(["-NoProfile", "-Command", &script])
        .output()
        .map_err(|e| format!("Screenshot failed: {}", e))?;

    if !output.status.success() {
        let err = String::from_utf8_lossy(&output.stderr);
        return Err(format!("Screenshot failed: {}", err));
    }

    if output_path.exists() {
        Ok(output_path.to_string_lossy().to_string())
    } else {
        Err("Screenshot file not created".to_string())
    }
}

/// Get cursor position
#[command]
pub fn get_cursor_position() -> Result<serde_json::Value, String> {
    let script = r#"
Add-Type -AssemblyName System.Windows.Forms
$p = [Windows.Forms.Cursor]::Position
Write-Output "$($p.X),$($p.Y)"
"#;

    let output = Command::new("powershell")
        .args(["-NoProfile", "-Command", script])
        .output()
        .map_err(|e| format!("Failed: {}", e))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    let trimmed = stdout.trim();

    if let Some((x_str, y_str)) = trimmed.split_once(',') {
        let x: i32 = x_str.trim().parse().unwrap_or(0);
        let y: i32 = y_str.trim().parse().unwrap_or(0);
        return Ok(serde_json::json!({"x": x, "y": y}));
    }

    Err("Failed to get cursor position".to_string())
}

/// Type text using enigo
#[command]
pub fn type_text(text: String) -> Result<(), String> {
    use enigo::{Enigo, Keyboard, Settings};

    let mut enigo =
        Enigo::new(&Settings::default()).map_err(|e| format!("Enigo init: {}", e))?;

    enigo.text(&text).map_err(|e| format!("Type error: {}", e))?;

    Ok(())
}

/// Simulate a mouse click at (x, y) using enigo
#[command]
pub fn mouse_click(x: i32, y: i32) -> Result<(), String> {
    use enigo::{Button, Coordinate, Direction, Enigo, Mouse, Settings};

    let mut enigo =
        Enigo::new(&Settings::default()).map_err(|e| format!("Enigo init: {}", e))?;

    enigo
        .move_mouse(x, y, Coordinate::Abs)
        .map_err(|e| format!("Move mouse: {}", e))?;

    enigo
        .button(Button::Left, Direction::Click)
        .map_err(|e| format!("Click: {}", e))?;

    Ok(())
}

/// Get environment variable value
#[command]
pub fn get_env_var(name: String) -> Result<String, String> {
    std::env::var(&name).map_err(|_| format!("Environment variable '{}' not found", name))
}
