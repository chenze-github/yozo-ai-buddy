use std::sync::Mutex;
use std::time::Duration;
use tauri::{command, AppHandle, Manager};

#[cfg(windows)]
mod win {
    use std::time::{Duration, Instant};
    use windows::Win32::Foundation::{BOOL, HWND, LPARAM, WPARAM, RECT, CloseHandle};
    use windows::Win32::UI::WindowsAndMessaging::*;

    const BM_CLICK: u32 = 0x00F5;

    // ── Window text / title ──────────────────────────────────────────

    pub fn get_text(hwnd: HWND) -> String {
        unsafe {
            let mut buf = [0u16; 512];
            let len = GetWindowTextW(hwnd, &mut buf);
            if len <= 0 {
                return String::new();
            }
            String::from_utf16_lossy(&buf[..len as usize])
        }
    }

    pub fn get_class_name(hwnd: HWND) -> String {
        unsafe {
            let mut buf = [0u16; 256];
            let len = GetClassNameW(hwnd, &mut buf);
            if len <= 0 {
                return String::new();
            }
            String::from_utf16_lossy(&buf[..len as usize])
        }
    }

    pub fn get_pid(hwnd: HWND) -> u32 {
        unsafe {
            let mut pid: u32 = 0;
            GetWindowThreadProcessId(hwnd, Some(&mut pid as *mut u32));
            pid
        }
    }

    // ── Snapshot visible windows of a given class ───────────────────
    pub fn snapshot_class_titles(class_name: &str) -> Vec<HWND> {
        struct SnapCtx {
            cls: String,
            wins: Vec<HWND>,
        }
        unsafe extern "system" fn snap_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
            let ctx = &mut *(lparam.0 as *mut SnapCtx);
            if !IsWindowVisible(hwnd).as_bool() {
                return BOOL(1);
            }
            if get_class_name(hwnd) == ctx.cls {
                ctx.wins.push(hwnd);
            }
            BOOL(1)
        }
        let mut ctx = SnapCtx {
            cls: class_name.to_string(),
            wins: Vec::new(),
        };
        unsafe {
            let _ = EnumWindows(Some(snap_proc), LPARAM(&mut ctx as *mut _ as isize));
        }
        ctx.wins
    }

    // ── Reparent into a target window ───────────────────────────────

    /// Estimated caption/border size Office keeps for its internal rendering.
    const OFFICE_FRAME: i32 = 8;

    pub fn reparent(hwnd: HWND, parent: HWND, x: i32, y: i32, w: i32, h: i32) -> Result<(), String> {
        unsafe {
            // Remove caption / thickframe / sysmenu, add CHILD style.
            // IMPORTANT: keep WS_DLGFRAME + WS_BORDER — Office relies on them
            // for its DirectX rendering; removing them causes the gray screen.
            let style = GetWindowLongPtrW(hwnd, GWL_STYLE) as u32;
            let remove = WS_OVERLAPPEDWINDOW.0
                | WS_CAPTION.0
                | WS_THICKFRAME.0
                | WS_MINIMIZEBOX.0
                | WS_MAXIMIZEBOX.0
                | WS_SYSMENU.0;
            // Keep WS_DLGFRAME, WS_BORDER so Office renders properly.
            // Add WS_CHILD so the window is embedded.
            let new_style = (style & !remove) | WS_CHILD.0 | WS_VISIBLE.0 | WS_CLIPSIBLINGS.0 | WS_CLIPCHILDREN.0;
            let _ = SetWindowLongPtrW(hwnd, GWL_STYLE, new_style as isize);

            // Remove extended styles that might interfere with embedding
            let ex_style = GetWindowLongPtrW(hwnd, GWL_EXSTYLE) as u32;
            let ex_remove = WS_EX_APPWINDOW.0 | WS_EX_WINDOWEDGE.0 | WS_EX_CLIENTEDGE.0 | WS_EX_DLGMODALFRAME.0;
            let _ = SetWindowLongPtrW(hwnd, GWL_EXSTYLE, (ex_style & !ex_remove) as isize);

            let _ = SetParent(hwnd, parent);

            // Convert screen coordinates (x,y) to client coordinates relative to parent.
            // After SetParent, SetWindowPos interprets positions as client coordinates.
            let mut parent_rect = RECT::default();
            let _ = GetWindowRect(parent, &mut parent_rect);
            let client_x = x - parent_rect.left;
            let client_y = y - parent_rect.top;

            // Position the window slightly wider and offset to hide the border/frame
            // that Office keeps for its internal rendering
            let _ = SetWindowPos(
                hwnd, HWND_TOP,
                client_x - OFFICE_FRAME, client_y - OFFICE_FRAME,
                w + OFFICE_FRAME * 2, h + OFFICE_FRAME * 2,
                SWP_SHOWWINDOW | SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOCOPYBITS,
            );

            let _ = ShowWindow(hwnd, SW_SHOWNORMAL);

            // Force Office to re-layout its rendering surface (fix gray screen)
            let lparam = ((h as u16 as u32) << 16) | (w as u16 as u32);
            let _ = PostMessageW(hwnd, WM_SIZE, WPARAM(SIZE_RESTORED as usize), LPARAM(lparam as isize));
            // Nudge by 1px and back to force a redraw
            let _ = SetWindowPos(hwnd, HWND_TOP, client_x - OFFICE_FRAME, client_y - OFFICE_FRAME, w + OFFICE_FRAME * 2 + 1, h + OFFICE_FRAME * 2, SWP_NOACTIVATE | SWP_NOCOPYBITS);
            let _ = SetWindowPos(hwnd, HWND_TOP, client_x - OFFICE_FRAME, client_y - OFFICE_FRAME, w + OFFICE_FRAME * 2, h + OFFICE_FRAME * 2, SWP_NOACTIVATE | SWP_NOCOPYBITS | SWP_FRAMECHANGED);

            let _ = SetForegroundWindow(parent);
        }
        Ok(())
    }

    pub fn move_window(hwnd: HWND, x: i32, y: i32, w: i32, h: i32) {
        unsafe {
            // Convert screen coordinates to client coordinates relative to the parent.
            // After SetParent, SetWindowPos interprets positions as client coordinates.
            let (cx, cy) = if let Ok(parent) = GetParent(hwnd) {
                let mut rect = RECT::default();
                if GetWindowRect(parent, &mut rect).is_ok() {
                    (x - rect.left, y - rect.top)
                } else {
                    (x, y)
                }
            } else {
                (x, y)
            };
            let _ = SetWindowPos(
                hwnd,
                None,
                cx - OFFICE_FRAME, cy - OFFICE_FRAME,
                w + OFFICE_FRAME * 2,
                h + OFFICE_FRAME * 2,
                SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW,
            );
        }
    }

    pub fn focus_window(hwnd: HWND) {
        unsafe {
            let _ = SetForegroundWindow(hwnd);
        }
    }

    pub fn is_window(hwnd: HWND) -> bool {
        unsafe { IsWindow(hwnd).as_bool() }
    }

    /// Forcefully terminate a process by PID. Used as last resort when WM_CLOSE fails.
    pub fn terminate_process(pid: u32) -> bool {
        unsafe {
            use windows::Win32::System::Threading::{OpenProcess, TerminateProcess, PROCESS_TERMINATE};
            let handle = match OpenProcess(PROCESS_TERMINATE, false, pid) {
                Ok(h) => h,
                Err(_) => return false,
            };
            let _ = TerminateProcess(handle, 1);
            let _ = CloseHandle(handle);
            true
        }
    }

    /// Hide the window without destroying it.
    pub fn hide_window(hwnd: HWND) {
        unsafe {
            let _ = ShowWindow(hwnd, SW_HIDE);
        }
    }

    /// Show the window (restore from hidden state).
    pub fn show_window(hwnd: HWND) {
        unsafe {
            let _ = ShowWindow(hwnd, SW_SHOWNORMAL);
        }
    }

    pub fn hwnd_value(h: HWND) -> isize {
        h.0 as isize
    }

    pub fn hwnd_from_value(v: isize) -> HWND {
        HWND(v as *mut _)
    }

    // ── Save-changes dialog helpers ──────────────────────────────────

    pub fn classify_button(text: &str) -> Option<u8> {
        let t = text.to_lowercase();
        if t.contains("不保存") || t.contains("don't save") || t.contains("do not save") {
            Some(1)
        } else if t.contains("取消") || t.contains("cancel") {
            Some(2)
        } else if t.contains("保存") || t.contains("save") {
            Some(0)
        } else {
            None
        }
    }

    struct BtnCtx {
        target: u8,
        found: Option<HWND>,
    }

    unsafe extern "system" fn btn_enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
        let ctx = &mut *(lparam.0 as *mut BtnCtx);
        let text = get_text(hwnd);
        if let Some(c) = classify_button(&text) {
            if c == ctx.target {
                ctx.found = Some(hwnd);
                return BOOL(0);
            }
        }
        BOOL(1)
    }

    pub fn find_button_by_action(parent: HWND, target: u8) -> Option<HWND> {
        let mut ctx = BtnCtx {
            target,
            found: None,
        };
        unsafe {
            let _ = EnumChildWindows(parent, Some(btn_enum_proc), LPARAM(&mut ctx as *mut _ as isize));
        }
        ctx.found
    }

    pub fn click_button(hwnd: HWND) {
        unsafe {
            let _ = PostMessageW(hwnd, BM_CLICK, WPARAM(0), LPARAM(0));
        }
    }

    // ── Process launch helpers ───────────────────────────────────────

    use std::ffi::OsStr;
    use std::os::windows::ffi::OsStrExt;
    use windows::Win32::System::Threading::GetProcessId;
    use windows::Win32::UI::Shell::{ShellExecuteExW, SHELLEXECUTEINFOW, SEE_MASK_NOCLOSEPROCESS};
    use windows::core::PCWSTR;

    /// Launch an Office app (WINWORD.EXE / EXCEL.EXE / POWERPNT.EXE) **hidden**
    /// via ShellExecuteExW (which searches App Paths registry).
    /// Optionally opens a document by passing it as lpParameters.
    /// Returns the PID of the new process (0 if unavailable, e.g. DDE to existing instance).
    pub fn launch_process_hidden(exe: &str, document: Option<&str>) -> Result<u32, String> {
        let exe_wide: Vec<u16> = OsStr::new(exe)
            .encode_wide()
            .chain(std::iter::once(0))
            .collect();

        let params_wide: Vec<u16> = match document {
            Some(doc) => {
                let p = format!("\"{}\"", doc);
                OsStr::new(&p).encode_wide().chain(std::iter::once(0)).collect()
            }
            None => vec![0],
        };

        let mut info = SHELLEXECUTEINFOW {
            cbSize: std::mem::size_of::<SHELLEXECUTEINFOW>() as u32,
            fMask: SEE_MASK_NOCLOSEPROCESS,
            lpFile: PCWSTR::from_raw(exe_wide.as_ptr()),
            lpParameters: PCWSTR::from_raw(params_wide.as_ptr()),
            nShow: SW_HIDE.0,
            ..Default::default()
        };

        unsafe {
            ShellExecuteExW(&mut info).map_err(|e| format!("ShellExecuteExW 失败: {}", e))?;
            if !info.hProcess.is_invalid() {
                let pid = GetProcessId(info.hProcess);
                let _ = CloseHandle(info.hProcess);
                return Ok(pid);
            }
            // No valid process handle (DDE to existing instance); caller falls back
            Ok(0)
        }
    }

    /// Find a window of `class_name` belonging to `pid` (visible or hidden).
    /// Polls up to `timeout`.
    pub fn find_window_by_pid(class_name: &str, pid: u32, timeout: Duration) -> Option<HWND> {
        struct FindPidCtx {
            cls: String,
            pid: u32,
            found: Option<HWND>,
        }
        unsafe extern "system" fn enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
            let ctx = &mut *(lparam.0 as *mut FindPidCtx);
            if get_class_name(hwnd) == ctx.cls && get_pid(hwnd) == ctx.pid {
                ctx.found = Some(hwnd);
                return BOOL(0);
            }
            BOOL(1)
        }

        let start = Instant::now();
        loop {
            let mut ctx = FindPidCtx {
                cls: class_name.to_string(),
                pid,
                found: None,
            };
            unsafe {
                let _ = EnumWindows(Some(enum_proc), LPARAM(&mut ctx as *mut _ as isize));
            }
            if let Some(h) = ctx.found {
                return Some(h);
            }
            if start.elapsed() >= timeout {
                return None;
            }
            std::thread::sleep(Duration::from_millis(250));
        }
    }

    /// Find ALL top-level windows of `class_name` belonging to `pid`.
    pub fn find_all_windows_by_pid(class_name: &str, pid: u32) -> Vec<HWND> {
        struct Ctx {
            cls: String,
            pid: u32,
            wins: Vec<HWND>,
        }
        unsafe extern "system" fn enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
            let ctx = &mut *(lparam.0 as *mut Ctx);
            if get_class_name(hwnd) == ctx.cls && get_pid(hwnd) == ctx.pid {
                ctx.wins.push(hwnd);
            }
            BOOL(1)
        }
        let mut ctx = Ctx {
            cls: class_name.to_string(),
            pid,
            wins: Vec::new(),
        };
        unsafe {
            let _ = EnumWindows(Some(enum_proc), LPARAM(&mut ctx as *mut _ as isize));
        }
        ctx.wins
    }

    /// Close (WM_CLOSE) every window in `list` except `keep_hwnd`.
    /// Waits up to 3 seconds for each window to close, handling save dialogs.
    pub fn close_sibling_windows(list: &[HWND], keep_hwnd: HWND, pid: u32) {
        // Send WM_CLOSE to all siblings
        for &w in list {
            if w == keep_hwnd { continue; }
            unsafe {
                if IsWindow(w).as_bool() {
                    let _ = PostMessageW(w, WM_CLOSE, WPARAM(0), LPARAM(0));
                }
            }
        }
        // Wait up to 3 seconds for all siblings to close
        let deadline = Instant::now() + Duration::from_secs(3);
        for &w in list {
            if w == keep_hwnd { continue; }
            while Instant::now() < deadline && unsafe { IsWindow(w).as_bool() } {
                if pid > 0 {
                    if let Some(dlg) = find_dialog(pid) {
                        if let Some(btn) = find_button_by_action(dlg, 1) {
                            click_button(btn);
                        }
                    }
                }
                std::thread::sleep(Duration::from_millis(100));
            }
        }
        // Force terminate process if any siblings remain
        for &w in list {
            if w == keep_hwnd { continue; }
            if unsafe { IsWindow(w).as_bool() } {
                if pid > 0 {
                    let _ = terminate_process(pid);
                }
                break;
            }
        }
    }

    /// Find a NEW window of `class_name` that didn't exist in `before` snapshot.
    /// Polls up to `timeout`. Uses HWND identity comparison (not title).
    pub fn find_new_window(class_name: &str, before: &[HWND], timeout: Duration) -> Option<HWND> {
        let start = Instant::now();
        loop {
            // Enumerate all visible windows of this class
            let mut ctx = SnapCtx {
                cls: class_name.to_string(),
                wins: Vec::new(),
            };
            unsafe {
                let _ = EnumWindows(Some(snap_proc), LPARAM(&mut ctx as *mut _ as isize));
            }
            // Return first one NOT in the before list
            for w in ctx.wins {
                if !before.iter().any(|b| *b == w) {
                    return Some(w);
                }
            }
            if start.elapsed() >= timeout {
                return None;
            }
            std::thread::sleep(Duration::from_millis(250));
        }
    }

    struct SnapCtx {
        cls: String,
        wins: Vec<HWND>,
    }

    unsafe extern "system" fn snap_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
        let ctx = &mut *(lparam.0 as *mut SnapCtx);
        if !IsWindowVisible(hwnd).as_bool() {
            return BOOL(1);
        }
        if get_class_name(hwnd) == ctx.cls {
            ctx.wins.push(hwnd);
        }
        BOOL(1)
    }

    struct DialogCtx {
        pid: u32,
        found: Option<HWND>,
    }

    unsafe extern "system" fn dlg_enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
        let ctx = &mut *(lparam.0 as *mut DialogCtx);
        if !IsWindowVisible(hwnd).as_bool() {
            return BOOL(1);
        }
        if get_class_name(hwnd) != "#32770" {
            return BOOL(1);
        }
        let mut pid: u32 = 0;
        GetWindowThreadProcessId(hwnd, Some(&mut pid as *mut u32));
        if pid == ctx.pid {
            ctx.found = Some(hwnd);
            return BOOL(0);
        }
        BOOL(1)
    }

    pub fn find_dialog(pid: u32) -> Option<HWND> {
        let mut ctx = DialogCtx { pid, found: None };
        unsafe {
            let _ = EnumWindows(Some(dlg_enum_proc), LPARAM(&mut ctx as *mut _ as isize));
        }
        ctx.found
    }
}

// ── App type ──────────────────────────────────────────────────────────

#[derive(PartialEq, Clone, Copy)]
enum AppType {
    Word,
    Excel,
    Powerpoint,
    Other,
}

fn app_type_from_path(path: &str) -> AppType {
    let l = path.to_lowercase();
    if l.ends_with(".doc") || l.ends_with(".docx") {
        AppType::Word
    } else if l.ends_with(".xls") || l.ends_with(".xlsx") {
        AppType::Excel
    } else if l.ends_with(".ppt") || l.ends_with(".pptx") {
        AppType::Powerpoint
    } else {
        AppType::Other
    }
}

fn app_class_name(at: AppType) -> &'static str {
    match at {
        AppType::Word => "OpusApp",
        AppType::Excel => "XLMAIN",
        AppType::Powerpoint => "PPTFrameClass",
        AppType::Other => "",
    }
}

// ── Global state ──────────────────────────────────────────────────────

struct EmbeddedState {
    hwnd: isize,
    pid: u32,
    #[allow(dead_code)]
    app_type: AppType,
    #[allow(dead_code)]
    path: String,
}

static EMBEDDED: Mutex<Option<EmbeddedState>> = Mutex::new(None);
static CURRENT_DIALOG: Mutex<Option<isize>> = Mutex::new(None);
// Serializes embed operations so two concurrent embeds cannot interleave.
static EMBED_LOCK: Mutex<()> = Mutex::new(());

// ── Main embed command ────────────────────────────────────────────────

#[command]
pub async fn embed_office_file(
    app: AppHandle,
    path: String,
    x: i32,
    y: i32,
    width: i32,
    height: i32,
) -> Result<bool, String> {
    #[cfg(not(windows))]
    {
        let _ = (app, path, x, y, width, height);
        return Err("Office embedding is only supported on Windows".into());
    }

    #[cfg(windows)]
    {
        // Prevent concurrent embed operations
        let _lock = EMBED_LOCK.lock().map_err(|e| e.to_string())?;

        let app_type = app_type_from_path(&path);
        if app_type == AppType::Other {
            return Err(format!("Unsupported file type: {}", path));
        }
        let class_name = app_class_name(app_type);
        let exe = match app_type {
            AppType::Word => "WINWORD.EXE",
            AppType::Excel => "EXCEL.EXE",
            AppType::Powerpoint => "POWERPNT.EXE",
            AppType::Other => return Err("不支持的文件类型".into()),
        };

        // 1. Close previous embedded window forcefully
        let prev = EMBEDDED.lock().map_err(|e| e.to_string())?.take();
        if let Some(p) = prev {
            let old_hwnd = win::hwnd_from_value(p.hwnd);
            if win::is_window(old_hwnd) {
                win::terminate_process(p.pid);
                // Spin briefly until the window is gone (typically <1 iteration)
                for _ in 0..10 {
                    if !win::is_window(old_hwnd) {
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(10));
                }
            }
        }

        // 2. Take a HWND snapshot BEFORE opening
        let before = win::snapshot_class_titles(class_name);

        // 3. Open the file via ShellExecuteExW hidden (searches App Paths)
        let pid = win::launch_process_hidden(exe, Some(&path))?;

        // 4. Wait for a NEW window (not in the before-snapshot)
        let hwnd = if pid > 0 {
            // New process – find by PID (fastest, no title collision)
            win::find_window_by_pid(class_name, pid, Duration::from_secs(20))
                .ok_or_else(|| format!("未检测到 {} 窗口", class_name))?
        } else {
            // PID unavailable (DDE to existing instance) – find by HWND snapshot
            win::find_new_window(class_name, &before, Duration::from_secs(20))
                .ok_or_else(|| format!("未检测到 {} 窗口", class_name))?
        };

        // 5. Get the actual PID (from the window, not the process handle)
        let actual_pid = win::get_pid(hwnd);

        // 6. Close any extra windows of the same class/PID
        let siblings = win::find_all_windows_by_pid(class_name, actual_pid);
        win::close_sibling_windows(&siblings, hwnd, actual_pid);

        // 7. Get parent window HWND and reparent
        let window = app
            .get_webview_window("main")
            .ok_or("未找到主窗口")?;
        let parent_hwnd = window.hwnd().map_err(|e| format!("获取窗口句柄失败: {}", e))?;
        let parent = win::hwnd_from_value(parent_hwnd.0 as isize);

        win::reparent(hwnd, parent, x, y, width, height)?;

        // 8. Record state
        let mut guard = EMBEDDED.lock().map_err(|e| e.to_string())?;
        *guard = Some(EmbeddedState {
            hwnd: win::hwnd_value(hwnd),
            pid: actual_pid,
            app_type,
            path: path.clone(),
        });

        Ok(true)
    }
}

#[command]
pub async fn embed_blank_office(
    app: AppHandle,
    app_kind: String,
    x: i32,
    y: i32,
    width: i32,
    height: i32,
) -> Result<bool, String> {
    #[cfg(not(windows))]
    {
        let _ = (app, app_kind, x, y, width, height);
        return Err("Office embedding is only supported on Windows".into());
    }

    #[cfg(windows)]
    {
        // Prevent concurrent embed operations
        let _lock = EMBED_LOCK.lock().map_err(|e| e.to_string())?;

        let (exe, class_name, new_app) = match app_kind.as_str() {
            "word" => ("winword.exe", "OpusApp", AppType::Word),
            "excel" => ("excel.exe", "XLMAIN", AppType::Excel),
            "powerpoint" => ("powerpnt.exe", "PPTFrameClass", AppType::Powerpoint),
            other => return Err(format!("未知的应用类型: {}", other)),
        };

        // Close previous embedded window forcefully
        let prev = EMBEDDED.lock().map_err(|e| e.to_string())?.take();
        if let Some(p) = prev {
            let old_hwnd = win::hwnd_from_value(p.hwnd);
            if win::is_window(old_hwnd) {
                win::terminate_process(p.pid);
                for _ in 0..10 {
                    if !win::is_window(old_hwnd) {
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(10));
                }
            }
        }

        // Launch Office hidden via CreateProcessW
        let pid = win::launch_process_hidden(exe, None)?;

        // Wait for the hidden window
        let hwnd = win::find_window_by_pid(class_name, pid, Duration::from_secs(20))
            .ok_or_else(|| format!("未检测到 {} 窗口", app_kind))?;

        // Close extra sibling windows
        let siblings = win::find_all_windows_by_pid(class_name, pid);
        win::close_sibling_windows(&siblings, hwnd, pid);

        let window = app
            .get_webview_window("main")
            .ok_or("未找到主窗口")?;
        let parent_hwnd = window.hwnd().map_err(|e| format!("获取窗口句柄失败: {}", e))?;
        let parent = win::hwnd_from_value(parent_hwnd.0 as isize);

        win::reparent(hwnd, parent, x, y, width, height)?;

        let mut guard = EMBEDDED.lock().map_err(|e| e.to_string())?;
        *guard = Some(EmbeddedState {
            hwnd: win::hwnd_value(hwnd),
            pid,
            app_type: new_app,
            path: format!("blank-{}", app_kind),
        });

        Ok(true)
    }
}

#[command]
pub fn resize_embedded_office(x: i32, y: i32, width: i32, height: i32) -> Result<bool, String> {
    let guard = EMBEDDED.lock().map_err(|e| e.to_string())?;
    if let Some(s) = guard.as_ref() {
        #[cfg(windows)]
        {
            let hwnd = win::hwnd_from_value(s.hwnd);
            if win::is_window(hwnd) {
                win::move_window(hwnd, x, y, width, height);
                return Ok(true);
            }
        }
        #[cfg(not(windows))]
        {
            let _ = (x, y, width, height);
        }
    }
    Ok(false)
}

#[command]
pub fn show_embedded_office(visible: bool) -> bool {
    let guard = match EMBEDDED.lock() {
        Ok(g) => g,
        Err(_) => return false,
    };
    if let Some(s) = guard.as_ref() {
        #[cfg(windows)]
        {
            let hwnd = win::hwnd_from_value(s.hwnd);
            if win::is_window(hwnd) {
                if visible {
                    win::show_window(hwnd);
                } else {
                    win::hide_window(hwnd);
                }
                return true;
            }
        }
        #[cfg(not(windows))]
        {
            let _ = visible;
        }
    }
    false
}

#[command]
pub fn close_embedded_office(_app: AppHandle) -> bool {
    let mut guard = match EMBEDDED.lock() {
        Ok(g) => g,
        Err(_) => return false,
    };
    if let Some(s) = guard.take() {
        #[cfg(windows)]
        {
            let hwnd = win::hwnd_from_value(s.hwnd);
            // Synchronous: kill the process directly. TerminateProcess is
            // instantaneous — no save dialogs, no polling, no background thread.
            win::terminate_process(s.pid);
            // The OS destroys the window within a few ms; spin briefly to
            // ensure it's gone before we return (typically <1 iteration).
            if win::is_window(hwnd) {
                for _ in 0..10 {
                    if !win::is_window(hwnd) {
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(10));
                }
            }
        }
        #[cfg(not(windows))]
        {
            let _ = _app;
        }
        return true;
    }
    false
}

#[command]
pub fn resolve_save_dialog(choice: u8) -> bool {
    let mut guard = match CURRENT_DIALOG.lock() {
        Ok(g) => g,
        Err(_) => return false,
    };
    if let Some(v) = guard.take() {
        #[cfg(windows)]
        {
            let dlg = win::hwnd_from_value(v);
            if win::is_window(dlg) {
                if let Some(btn) = win::find_button_by_action(dlg, choice) {
                    win::click_button(btn);
                    return true;
                }
            }
        }
        #[cfg(not(windows))]
        {
            let _ = choice;
        }
    }
    false
}

#[command]
pub fn focus_embedded_office() -> bool {
    let guard = match EMBEDDED.lock() {
        Ok(g) => g,
        Err(_) => return false,
    };
    if let Some(s) = guard.as_ref() {
        #[cfg(windows)]
        {
            let hwnd = win::hwnd_from_value(s.hwnd);
            if win::is_window(hwnd) {
                win::focus_window(hwnd);
                return true;
            }
        }
        #[cfg(not(windows))]
        {
            let _ = s;
        }
    }
    false
}

#[command]
pub fn is_office_embedded() -> bool {
    let guard = match EMBEDDED.lock() {
        Ok(g) => g,
        Err(_) => return false,
    };
    if let Some(s) = guard.as_ref() {
        #[cfg(windows)]
        {
            let hwnd = win::hwnd_from_value(s.hwnd);
            return win::is_window(hwnd);
        }
        #[cfg(not(windows))]
        {
            let _ = s;
        }
    }
    false
}
