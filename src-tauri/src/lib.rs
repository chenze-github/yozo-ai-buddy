mod commands;

use tauri::{
    menu::{MenuBuilder, MenuItemBuilder},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    Manager,
    RunEvent,
    Runtime,
};

fn toggle_window<R: Runtime>(app: &tauri::AppHandle<R>) {
    if let Some(window) = app.get_webview_window("main") {
        if window.is_visible().unwrap_or(true) {
            window.hide().ok();
        } else {
            window.show().ok();
            window.set_focus().ok();
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _argv, _cwd| {
            // Bring existing instance to front
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.show();
                let _ = window.set_focus();
            }
        }))
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            // --- Tray Icon ---
            let show_hide = MenuItemBuilder::with_id("show_hide", "显示/隐藏窗口")
                .build(app)?;
            let quit = MenuItemBuilder::with_id("quit", "退出")
                .build(app)?;

            let menu = MenuBuilder::new(app)
                .item(&show_hide)
                .separator()
                .item(&quit)
                .build()?;

            TrayIconBuilder::new()
                .menu(&menu)
                .tooltip("Yozo AI Buddy")
                .icon(app.default_window_icon().unwrap().clone())
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "show_hide" => {
                        toggle_window(app);
                    }
                    "quit" => {
                        app.exit(0);
                    }
                    _ => {}
                })
                .build(app)?;

            // --- Window close → hide to tray ---
            let handle = app.handle().clone();
            if let Some(window) = app.get_webview_window("main") {
                window.on_window_event(move |event| {
                    if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                        api.prevent_close();
                        if let Some(w) = handle.get_webview_window("main") {
                            w.hide().ok();
                        }
                    }
                });
            }

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::files::list_directory,
            commands::files::read_text_file,
            commands::files::read_file_bytes,
            commands::files::write_text_file,
            commands::files::search_files,
            commands::files::create_directory,
            commands::desktop::list_windows,
            commands::desktop::focus_window,
            commands::desktop::open_path,
            commands::desktop::take_screenshot,
            commands::desktop::get_cursor_position,
            commands::desktop::type_text,
            commands::desktop::mouse_click,
            commands::desktop::get_desktop_path,
            commands::desktop::get_env_var,
            commands::llm::chat_completion,
            commands::llm::chat_completion_stream,
            commands::llm::list_models,
            commands::office_embed::embed_office_file,
            commands::office_embed::embed_blank_office,
            commands::office_embed::resize_embedded_office,
            commands::office_embed::show_embedded_office,
            commands::office_embed::close_embedded_office,
            commands::office_embed::focus_embedded_office,
            commands::office_embed::is_office_embedded,
            commands::office_embed::resolve_save_dialog,
            commands::local_llm::list_local_models,
            commands::local_llm::download_model,
            commands::local_llm::check_llamacpp_exe,
            commands::local_llm::start_llamacpp_server,
            commands::local_llm::stop_llamacpp_server,
            commands::local_llm::get_llamacpp_status,
            commands::mcp::mcp_add_server,
            commands::mcp::mcp_remove_server,
            commands::mcp::mcp_list_servers,
            commands::mcp::mcp_list_all_tools,
            commands::mcp::mcp_call_tool,
            commands::mcp::mcp_refresh_tools,
            commands::mcp::mcp_build_tools_prompt,
        ])
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    // Run event loop — catch tray icon clicks
    app.run(|app_handle, event| {
        if let RunEvent::TrayIconEvent(tray_event) = event {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = tray_event
            {
                toggle_window(app_handle);
            }
        }
    });
}
