use futures::StreamExt;
use serde::{Deserialize, Serialize};
use tauri::{command, AppHandle, Emitter};

/// Chat message structure (supports text + images + tool calls via serde_json::Value)
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ChatMessage {
    pub role: String,
    #[serde(default)]
    pub content: serde_json::Value,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tool_calls: Option<Vec<ToolCall>>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tool_call_id: Option<String>,
}

/// A tool call requested by the model (OpenAI function-calling format)
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ToolCall {
    pub id: String,
    #[serde(default = "default_function_type", rename = "type")]
    pub function_type: String,
    pub function: ToolFunction,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ToolFunction {
    pub name: String,
    #[serde(default)]
    pub arguments: String,
}

/// A tool definition exposed to the model
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ToolDef {
    #[serde(default = "default_function_type", rename = "type")]
    pub function_type: String,
    pub function: ToolFunctionDef,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct ToolFunctionDef {
    pub name: String,
    pub description: String,
    pub parameters: serde_json::Value,
}

/// Structured result of a chat completion (may carry tool calls)
#[derive(Debug, Serialize)]
pub struct ChatResult {
    pub content: Option<String>,
    pub tool_calls: Option<Vec<ToolCall>>,
}

fn default_function_type() -> String {
    "function".to_string()
}

/// LLM config
#[derive(Debug, Serialize, Deserialize)]
pub struct LlmConfig {
    pub endpoint: String,
    pub api_key: String,
    pub model: String,
}

#[derive(Debug, Serialize)]
struct ChatRequest {
    model: String,
    messages: Vec<ChatMessage>,
    stream: bool,
    max_tokens: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    tools: Option<Vec<ToolDef>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    tool_choice: Option<String>,
}

#[derive(Debug, Deserialize)]
struct ChatResponse {
    choices: Vec<Choice>,
    #[serde(skip_serializing_if = "Option::is_none")]
    error: Option<ApiError>,
}

#[derive(Debug, Deserialize)]
struct Choice {
    message: ChatMessage,
}

#[derive(Debug, Deserialize)]
struct StreamChunk {
    choices: Vec<StreamChoice>,
}

#[derive(Debug, Deserialize)]
struct StreamChoice {
    delta: StreamDelta,
}

#[derive(Debug, Deserialize)]
struct StreamDelta {
    #[serde(default)]
    content: Option<String>,
}

#[derive(Debug, Deserialize)]
struct ApiError {
    message: String,
}

/// Non-streaming chat completion (supports optional tools for agent loops)
#[command]
pub async fn chat_completion(
    config: LlmConfig,
    messages: Vec<ChatMessage>,
    tools: Option<Vec<ToolDef>>,
) -> Result<ChatResult, String> {
    let url = format!(
        "{}/chat/completions",
        config.endpoint.trim_end_matches('/')
    );

    let body = ChatRequest {
        model: config.model,
        messages,
        stream: false,
        max_tokens: 4096,
        tool_choice: tools.as_ref().map(|_| "auto".to_string()),
        tools,
    };

    let client = reqwest::Client::new();
    let resp = client
        .post(&url)
        .header("Authorization", format!("Bearer {}", config.api_key))
        .header("Content-Type", "application/json")
        .json(&body)
        .send()
        .await
        .map_err(|e| format!("Network error: {}", e))?;

    if !resp.status().is_success() {
        let status = resp.status();
        let text = resp.text().await.unwrap_or_default();
        return Err(format!("API error ({}): {}", status, text));
    }

    let chat_resp: ChatResponse = resp.json().await.map_err(|e| format!("Parse error: {}", e))?;

    if let Some(err) = chat_resp.error {
        return Err(format!("API error: {}", err.message));
    }

    let msg = chat_resp
        .choices
        .into_iter()
        .next()
        .map(|c| c.message)
        .ok_or_else(|| "No response from model".to_string())?;

    let content = match msg.content {
        serde_json::Value::String(s) => Some(s),
        serde_json::Value::Array(arr) => {
            let texts: Vec<String> = arr
                .iter()
                .filter_map(|v| v.get("text").and_then(|t| t.as_str().map(String::from)))
                .collect();
            if texts.is_empty() { None } else { Some(texts.join("\n")) }
        }
        serde_json::Value::Null => None,
        other => Some(other.to_string()),
    };

    Ok(ChatResult {
        content,
        tool_calls: msg.tool_calls,
    })
}

/// Streaming chat completion — emits events to frontend
#[command]
pub async fn chat_completion_stream(
    app: AppHandle,
    config: LlmConfig,
    messages: Vec<ChatMessage>,
) -> Result<(), String> {
    let url = format!(
        "{}/chat/completions",
        config.endpoint.trim_end_matches('/')
    );

    let body = ChatRequest {
        model: config.model,
        messages,
        stream: true,
        max_tokens: 4096,
        tool_choice: None,
        tools: None,
    };

    let client = reqwest::Client::new();
    let resp = client
        .post(&url)
        .header("Authorization", format!("Bearer {}", config.api_key))
        .header("Content-Type", "application/json")
        .json(&body)
        .send()
        .await
        .map_err(|e| format!("Network error: {}", e))?;

    if !resp.status().is_success() {
        let status = resp.status();
        let text = resp.text().await.unwrap_or_default();
        app.emit("chat-stream-error", format!("API error ({}): {}", status, text))
            .ok();
        return Err(format!("API error ({}): {}", status, text));
    }

    let mut stream = resp.bytes_stream();

    while let Some(chunk_result) = stream.next().await {
        let chunk = match chunk_result {
            Ok(c) => c,
            Err(e) => {
                app.emit("chat-stream-error", format!("Stream error: {}", e))
                    .ok();
                return Err(format!("Stream error: {}", e));
            }
        };

        let text = String::from_utf8_lossy(&chunk);

        // SSE format: "data: {...}\n\n"
        for line in text.lines() {
            let line = line.trim();
            if line.is_empty() {
                continue;
            }
            if line == "data: [DONE]" {
                app.emit("chat-stream-done", ()).ok();
                return Ok(());
            }
            if let Some(json_str) = line.strip_prefix("data: ") {
                match serde_json::from_str::<StreamChunk>(json_str) {
                    Ok(parsed) => {
                        for choice in parsed.choices {
                            if let Some(ref content) = choice.delta.content {
                                app.emit("chat-stream-chunk", content).ok();
                            }
                        }
                    }
                    Err(e) => {
                        // silently skip parse errors (some lines may be keep-alive)
                        eprintln!("SSE parse warning: {} — line: {}", e, json_str);
                    }
                }
            }
        }
    }

    app.emit("chat-stream-done", ()).ok();
    Ok(())
}

/// List available models from OpenAI-compatible API
#[command]
pub async fn list_models(endpoint: String, api_key: String) -> Result<Vec<String>, String> {
    let url = format!("{}/models", endpoint.trim_end_matches('/'));
    let client = reqwest::Client::new();
    let mut req = client.get(&url);
    if !api_key.is_empty() {
        req = req.header("Authorization", format!("Bearer {}", api_key));
    }
    let resp = req.send().await.map_err(|e| format!("Network error: {}", e))?;

    if !resp.status().is_success() {
        let text = resp.text().await.unwrap_or_default();
        return Err(format!("API error: {}", text));
    }

    #[derive(Deserialize)]
    struct ModelsResponse {
        data: Vec<ModelEntry>,
    }
    #[derive(Deserialize)]
    struct ModelEntry {
        id: String,
    }

    let models: ModelsResponse = resp.json().await.map_err(|e| format!("Parse error: {}", e))?;
    Ok(models.data.into_iter().map(|m| m.id).collect())
}
