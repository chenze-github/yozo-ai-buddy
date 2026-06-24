package com.yozo.office;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.util.HashMap;
import java.util.Map;

/**
 * 永中 Office Java 适配层 - 主程序
 * 
 * 功能：
 * 1. 通过 stdio 与 Python MCP Server 通信
 * 2. 加载 Yozo_Office.jar 并调用永中 Office API
 * 3. 返回 JSON 格式的执行结果
 * 
 * 通信协议：
 * - 输入：JSON 字符串（一行）
 * - 输出：JSON 字符串（一行）
 */
public class YozoOfficeAdapter {
    
    private static final Gson gson = new GsonBuilder().setPrettyPrinting().create();
    
    // 控制器实例
    private WPSController wpsController;
    private ETController etController;
    private WPPController wppController;
    
    // 运行状态
    private boolean running;
    
    public YozoOfficeAdapter() {
        this.wpsController = new WPSController();
        this.etController = new ETController();
        this.wppController = new WPPController();
        this.running = true;
    }
    
    /**
     * 主循环 - 从 stdin 读取命令，执行并返回结果
     */
    public void run() {
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(System.in));
             PrintWriter writer = new PrintWriter(System.out, true)) {
            
            String line;
            while (running && (line = reader.readLine()) != null) {
                try {
                    // 解析请求
                    JsonObject request = JsonParser.parseString(line).getAsJsonObject();
                    String action = request.get("action").getAsString();
                    JsonObject params = request.has("params") ? 
                        request.get("params").getAsJsonObject() : new JsonObject();
                    
                    // 执行操作
                    JsonObject response = executeAction(action, params);
                    
                    // 返回结果
                    writer.println(gson.toJson(response));
                    
                } catch (Exception e) {
                    // 返回错误响应
                    JsonObject errorResponse = new JsonObject();
                    errorResponse.addProperty("status", "error");
                    errorResponse.addProperty("error", e.getMessage());
                    writer.println(gson.toJson(errorResponse));
                    e.printStackTrace();
                }
            }
            
        } catch (Exception e) {
            System.err.println("Adapter error: " + e.getMessage());
            e.printStackTrace();
        }
    }
    
    /**
     * 执行具体操作
     */
    private JsonObject executeAction(String action, JsonObject params) {
        JsonObject response = new JsonObject();
        
        try {
            // 连接/断开连接
            if ("connect".equals(action)) {
                String app = params.get("app").getAsString();
                response = handleConnect(app);
                
            } else if ("disconnect".equals(action)) {
                String app = params.get("app").getAsString();
                response = handleDisconnect(app);
                
            // 永中文字 (WPS) 操作
            } else if (action.startsWith("wps.")) {
                response = wpsController.handleAction(action.substring(4), params);
                
            // 永中表格 (ET) 操作
            } else if (action.startsWith("et.")) {
                response = etController.handleAction(action.substring(3), params);
                
            // 永中简报 (WPP) 操作
            } else if (action.startsWith("wpp.")) {
                response = wppController.handleAction(action.substring(4), params);
                
            // 退出
            } else if ("exit".equals(action)) {
                running = false;
                response.addProperty("status", "success");
                response.addProperty("message", "Adapter exiting");
                
            } else {
                response.addProperty("status", "error");
                response.addProperty("error", "Unknown action: " + action);
            }
            
        } catch (Exception e) {
            response.addProperty("status", "error");
            response.addProperty("error", e.getMessage());
        }
        
        return response;
    }
    
    /**
     * 处理连接请求
     */
    private JsonObject handleConnect(String app) {
        JsonObject response = new JsonObject();
        
        try {
            if ("wps".equals(app)) {
                wpsController.connect();
            } else if ("et".equals(app)) {
                etController.connect();
            } else if ("wpp".equals(app)) {
                wppController.connect();
            } else {
                throw new IllegalArgumentException("Unknown app: " + app);
            }
            
            response.addProperty("status", "success");
            response.addProperty("message", "Connected to " + app);
            
        } catch (Exception e) {
            response.addProperty("status", "error");
            response.addProperty("error", e.getMessage());
        }
        
        return response;
    }
    
    /**
     * 处理断开连接请求
     */
    private JsonObject handleDisconnect(String app) {
        JsonObject response = new JsonObject();
        
        try {
            if ("wps".equals(app)) {
                wpsController.disconnect();
            } else if ("et".equals(app)) {
                etController.disconnect();
            } else if ("wpp".equals(app)) {
                wppController.disconnect();
            }
            
            response.addProperty("status", "success");
            response.addProperty("message", "Disconnected from " + app);
            
        } catch (Exception e) {
            response.addProperty("status", "error");
            response.addProperty("error", e.getMessage());
        }
        
        return response;
    }
    
    /**
     * 主函数
     */
    public static void main(String[] args) {
        System.err.println("Yozo Office Adapter starting...");
        
        YozoOfficeAdapter adapter = new YozoOfficeAdapter();
        adapter.run();
        
        System.err.println("Yozo Office Adapter exited.");
    }
}
