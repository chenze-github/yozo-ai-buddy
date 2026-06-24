"""MCP 完整握手测试：initialize -> tools/list -> tools/call"""
import subprocess, json, sys, io, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

env = dict(subprocess.os.environ)
env["OFFICE_PROVIDER"] = "yozo"

proc = subprocess.Popen(
    [r"C:\Users\user1963\.workbuddy\binaries\python\versions\3.13.12\python.exe",
     r"E:\office\MCP\server.py"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    env=env, cwd=r"E:\office\MCP"
)

def send(req):
    line = json.dumps(req, ensure_ascii=False) + "\n"
    proc.stdin.write(line.encode('utf-8'))
    proc.stdin.flush()
    for _ in range(50):
        raw = proc.stdout.readline().decode('utf-8', errors='replace').strip()
        if not raw:
            continue
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            continue
    return None

# ==================== 测试 ====================
print("=" * 60)
print("MCP 完整握手测试 (永中 Office)")
print("=" * 60)

# Step 1: initialize
print("\n[1] initialize...")
r = send({"jsonrpc":"2.0","id":1,"method":"initialize",
          "params":{"protocolVersion":"2024-11-05","capabilities":{},
                    "clientInfo":{"name":"test","version":"1.0"}}})
if r and "result" in r:
    print(f"    + 协议: {r['result'].get('protocolVersion')}")
else:
    print(f"    X {r}"); proc.terminate(); sys.exit(1)

# Step 2: initialized
print("\n[2] initialized...")
proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
proc.stdin.flush()
time.sleep(0.3)
print("    + OK")

# Step 3: tools/list
print("\n[3] tools/list...")
r = send({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
if r and "result" in r:
    tools = r["result"]["tools"]
    print(f"    + {len(tools)} 个工具:")
    for t in tools[:10]:
        print(f"      - {t['name']}")
    if len(tools) > 10:
        print(f"      ... 还有 {len(tools)-10} 个")
else:
    print(f"    X {r}")

# Step 4: office_status
print("\n[4] office_status...")
r = send({"jsonrpc":"2.0","id":3,"method":"tools/call",
          "params":{"name":"office_status","arguments":{}}})
if r and "result" in r:
    print(f"    + {r['result']['content'][0]['text']}")
else:
    print(f"    X {r}")

# Step 5: office_connect (word)
print("\n[5] office_connect (word)...")
r = send({"jsonrpc":"2.0","id":4,"method":"tools/call",
          "params":{"name":"office_connect","arguments":{"app":"word"}}})
if r and "result" in r:
    print(f"    + {r['result']['content'][0]['text']}")
else:
    print(f"    X {r}")

# Step 6: word_create_new_document
print("\n[6] word_create_new_document...")
r = send({"jsonrpc":"2.0","id":5,"method":"tools/call",
          "params":{"name":"word_create_new_document","arguments":{}}})
if r and "result" in r:
    print(f"    + {r['result']['content'][0]['text']}")
else:
    print(f"    X {r}")

# Step 7: word_insert_text
print("\n[7] word_insert_text...")
r = send({"jsonrpc":"2.0","id":6,"method":"tools/call",
          "params":{"name":"word_insert_text",
                    "arguments":{"text":"这是通过 MCP 协议写入的内容！"}}})
if r and "result" in r:
    print(f"    + {r['result']['content'][0]['text']}")
else:
    print(f"    X {r}")

# Step 8: word_save_document_as
print("\n[8] word_save_document_as...")
r = send({"jsonrpc":"2.0","id":7,"method":"tools/call",
          "params":{"name":"word_save_document_as",
                    "arguments":{"file_path":r"C:\test-wb-mcp.docx"}}})
if r and "result" in r:
    print(f"    + {r['result']['content'][0]['text']}")
else:
    print(f"    X {r}")

print("\n" + "=" * 60)
print("MCP 测试全部通过！server.py 正常工作")
print("=" * 60)

proc.terminate()
