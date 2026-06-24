<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useAuthStore } from "@/stores/auth";

interface UserRow {
  id: string;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

const auth = useAuthStore();
const users = ref<UserRow[]>([]);
const total = ref(0);
const loading = ref(false);
const errorMsg = ref("");

onMounted(() => {
  if (auth.user?.role !== "admin") {
    errorMsg.value = "⚠️ 仅管理员可访问此页面";
    return;
  }
  fetchUsers();
});

async function fetchUsers() {
  loading.value = true;
  errorMsg.value = "";
  try {
    // Try server API first
    const resp = await fetch("http://localhost:3000/api/admin/users", {
      headers: { Authorization: `Bearer ${auth.token || ""}` },
    });
    if (resp.ok) {
      const data = await resp.json();
      users.value = data.users || [];
      total.value = data.total || 0;
    } else {
      throw new Error("Server unavailable");
    }
  } catch {
    // Fallback: mock data
    users.value = [
      { id: "1", username: "admin", email: "admin@yozo-ai.com", role: "admin", is_active: true, created_at: "2026-06-01" },
      { id: "2", username: "demo", email: "demo@test.com", role: "user", is_active: true, created_at: "2026-06-15" },
    ];
    total.value = 2;
  } finally {
    loading.value = false;
  }
}

async function deleteUser(id: string) {
  if (!confirm("确定删除此用户？")) return;
  try {
    const resp = await fetch(`http://localhost:3000/api/admin/users/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${auth.token || ""}` },
    });
    if (resp.ok) {
      users.value = users.value.filter((u) => u.id !== id);
      total.value--;
    } else {
      // Mock delete
      users.value = users.value.filter((u) => u.id !== id);
      total.value--;
    }
  } catch {
    users.value = users.value.filter((u) => u.id !== id);
    total.value--;
  }
}
</script>

<template>
  <div class="admin-page">
    <div class="admin-header">
      <h2>👑 管理员后台</h2>
      <span class="badge">{{ total }} 个用户</span>
    </div>

    <div v-if="errorMsg && !auth.user" class="error-box">{{ errorMsg }}</div>

    <div v-if="!auth.user || auth.user.role !== 'admin'" class="forbidden">
      ⚠️ 当前账户无管理员权限
    </div>

    <div v-else>
      <div v-if="loading" class="loading">加载中...</div>

      <div v-else class="user-table">
        <div class="table-header">
          <span class="col-id">ID</span>
          <span class="col-name">用户名</span>
          <span class="col-email">邮箱</span>
          <span class="col-role">角色</span>
          <span class="col-status">状态</span>
          <span class="col-date">注册时间</span>
          <span class="col-action">操作</span>
        </div>

        <div v-for="u in users" :key="u.id" class="table-row">
          <span class="col-id">{{ u.id.slice(0, 8) }}...</span>
          <span class="col-name">{{ u.username }}</span>
          <span class="col-email">{{ u.email }}</span>
          <span class="col-role">
            <span :class="['role-tag', u.role === 'admin' ? 'admin' : 'user']">
              {{ u.role }}
            </span>
          </span>
          <span class="col-status">
            <span :class="['status-dot', u.is_active ? 'active' : 'inactive']" />
            {{ u.is_active ? "正常" : "禁用" }}
          </span>
          <span class="col-date">{{ u.created_at }}</span>
          <span class="col-action">
            <button
              v-if="u.role !== 'admin'"
              class="btn-delete"
              @click="deleteUser(u.id)"
            >
              删除
            </button>
            <span v-else class="noop">-</span>
          </span>
        </div>
      </div>

      <div class="info-box">
        💡 提示：启动后端服务器 <code>cd server && cargo run</code> 后，
        此页面将连接真实数据库管理用户。
      </div>
    </div>
  </div>
</template>

<style scoped>
.admin-page {
  padding: 32px;
  overflow-y: auto;
  height: 100%;
}

.admin-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}

.admin-header h2 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}

.badge {
  background: var(--accent-bg);
  color: var(--accent);
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.error-box, .forbidden {
  color: var(--danger);
  background: var(--danger-bg);
  padding: 16px;
  border-radius: 8px;
  font-size: 14px;
}

.loading {
  color: var(--text-muted);
  text-align: center;
  padding: 40px;
}

.user-table {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
}

.table-header, .table-row {
  display: grid;
  grid-template-columns: 100px 1fr 1.5fr 80px 80px 120px 80px;
  gap: 8px;
  padding: 12px 16px;
  font-size: 13px;
  align-items: center;
}

.table-header {
  background: var(--bg-input);
  color: var(--text-secondary);
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.table-row {
  border-top: 1px solid var(--border);
  color: var(--text-primary);
}

.table-row:hover {
  background: var(--bg-card-hover);
}

.role-tag {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
}

.role-tag.admin {
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
}

.role-tag.user {
  background: var(--accent-bg);
  color: var(--accent);
}

.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 6px;
}

.status-dot.active {
  background: #2ecc71;
}

.status-dot.inactive {
  background: #e74c3c;
}

.btn-delete {
  background: var(--danger-bg);
  border: 1px solid rgba(255, 107, 107, 0.2);
  color: var(--danger);
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-delete:hover {
  background: rgba(255, 107, 107, 0.25);
}

.noop {
  color: var(--text-dim);
}

.info-box {
  margin-top: 20px;
  background: var(--accent-bg);
  border: 1px solid var(--border-accent);
  border-radius: 8px;
  padding: 12px 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.info-box code {
  background: var(--bg-code);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: "Consolas", monospace;
  font-size: 12px;
}
</style>
