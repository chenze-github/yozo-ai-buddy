"""Fix duplicate MCP sections in Settings.vue - clean approach."""
import sys

path = r'E:\office\yozo-ai-buddy\src\views\Settings.vue'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

sys.stdout.reconfigure(encoding='utf-8')

# Find all MCP section boundaries by tracking section start/end patterns
# Each MCP section starts with "    <!-- MCP 服务器 -->" and contains
# the full template. We'll track them by line numbers.

# Strategy: find lines that start MCP sections, then for each find the
# matching closing </div> at the same indentation level (4 spaces from 
# the section div opening).

mcp_starts = []
for i, line in enumerate(lines):
    if line.strip() == '<!-- MCP 服务器 -->' and i+1 < len(lines) and 'class="section"' in lines[i+1]:
        mcp_starts.append(i)

print(f"Found {len(mcp_starts)} MCP sections at lines: {[s+1 for s in mcp_starts]}")

# For each MCP section, find its end line.
# The section starts at line i with <div class="section"> (line i+1)
# and we need to find the matching </div> that closes it.
# Inside the section there are nested <div>s. We need to count depth.

mcp_blocks = []  # list of (start_line, end_line) 0-based
for s in mcp_starts:
    # The section div opens at line s+1
    depth = 0
    end = None
    for j in range(s+1, len(lines)):
        ln = lines[j]
        opens = ln.count('<div')
        closes = ln.count('</div>')
        depth += opens - closes
        if depth == 0:
            end = j
            break
    if end is not None:
        mcp_blocks.append((s, end))
        # Verify what's after
        after = [lines[k].strip() for k in range(end+1, min(end+4, len(lines)))]
        print(f"  MCP lines {s+1}-{end+1}, after: {after}")

# Now we have all MCP section boundaries
# Determine which one to keep (the 3rd one, between Skills and Local LLM)
# We know from the structure that it's index 2 (0-based)
KEEP_INDEX = 2  # 0-based: 1st=config→Theme, 2nd=Theme→Skills, 3rd=Skills→LocalLLM ← KEEP

# Build new file content without the duplicate MCP sections
new_lines = []
in_mcp = False
skip_until = -1
for i, line in enumerate(lines):
    # Check if we're in a section to skip
    if skip_until >= i:
        continue
    
    # Check if this line starts an MCP section we want to remove
    removed_count = 0
    for mi, (s, e) in enumerate(mcp_blocks):
        if i == s and mi != KEEP_INDEX:
            # Skip this entire MCP section
            skip_until = e
            removed_count += 1
            print(f"  Removing MCP #{mi+1} (lines {s+1}-{e+1})")
            break
    
    if skip_until >= i:
        continue
    
    new_lines.append(line)

# Write back
with open(path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"\nDone! Wrote {len(new_lines)} lines (was {len(lines)} lines)")
print(f"Removed {len(mcp_blocks) - 1} duplicate MCP sections")
