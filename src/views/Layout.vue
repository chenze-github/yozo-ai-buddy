<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from "vue";
import { useAuthStore } from "@/stores/auth";
import { useRouter, useRoute } from "vue-router";

interface ChatTask {
  id: string; title: string; context: string;
  messages: any[]; createdAt: string; updatedAt: string;
}

const auth = useAuthStore();
const router = useRouter();
const route = useRoute();

const tasks = ref<ChatTask[]>([]);
const isAdmin = computed(() => auth.user?.role === "admin");

function loadTasks() {
  try { const r = localStorage.getItem("chat_tasks"); if (r) tasks.value = JSON.parse(r); } catch { tasks.value = []; }
}

function isActive(id: string): boolean {
  return route.query.task === id || (route.path === "/chat" && !route.query.task && tasks.value[0]?.id === id);
}

function openTask(id: string) {
  router.push("/chat?task=" + id);
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const sameDay = d.toDateString() === now.toDateString();
  if (sameDay) return `${d.getHours().toString().padStart(2,"0")}:${d.getMinutes().toString().padStart(2,"0")}`;
  const yesterday = new Date(now); yesterday.setDate(yesterday.getDate() - 1);
  if (d.toDateString() === yesterday.toDateString()) return "昨天";
  return `${d.getMonth()+1}/${d.getDate()}`;
}

onMounted(() => {
  loadTasks();
  window.addEventListener("tasks-updated", loadTasks);
});
onUnmounted(() => {
  window.removeEventListener("tasks-updated", loadTasks);
});
</script>

<template>
  <div class="layout">
    <!-- Left sidebar -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <h2>YAB</h2>
      </div>
      <nav class="nav">
        <router-link to="/chat" class="nav-item">💬 新对话</router-link>
        <router-link v-if="isAdmin" to="/admin" class="nav-item">👑 管理</router-link>
        <router-link to="/settings" class="nav-item">⚙️ 设置</router-link>
      </nav>

      <!-- Task history -->
      <div class="task-section" v-if="tasks.length > 0">
        <div class="task-section-title">📋 历史任务</div>
        <div class="task-list">
          <div
            v-for="t in [...tasks].sort((a,b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()).slice(0, 15)"
            :key="t.id"
            :class="['task-item', { active: isActive(t.id) }]"
            @click="openTask(t.id)"
          >
            <div class="task-item-title">{{ t.title }}</div>
            <div class="task-item-info">
              <span class="task-msg-count">{{ t.messages.length }} 条</span>
              <span class="task-date">{{ formatDate(t.updatedAt) }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="user-info">
          <span class="avatar">{{ auth.user?.username?.charAt(0).toUpperCase() }}</span>
          <div class="user-meta">
            <span class="username">{{ auth.user?.username }}</span>
            <span v-if="isAdmin" class="role-badge">admin</span>
          </div>
        </div>
        <button class="logout-btn" @click="auth.logout(); router.push('/login')">退出</button>
      </div>
    </aside>

    <!-- Main content -->
    <main class="main">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.layout { display: flex; height: 100vh; background: var(--bg-app); color: var(--text-primary); }

.sidebar {
  width: 220px; background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  display: flex; flex-direction: column; padding: 16px; flex-shrink: 0;
}

.sidebar-header h2 {
  font-size: 18px; font-weight: 700; margin-bottom: 24px;
  background: var(--gradient);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}

.nav { display: flex; flex-direction: column; gap: 4px; }

.nav-item {
  padding: 10px 12px; border-radius: 8px;
  color: var(--text-secondary); text-decoration: none; font-size: 14px; transition: all .2s;
}
.nav-item:hover, .nav-item.router-link-active {
  background: var(--bg-card-hover); color: var(--text-primary);
}

/* Task section */
.task-section {
  flex: 1; overflow-y: auto; margin-top: 8px;
  border-top: 1px solid var(--border); padding-top: 8px;
}
.task-section-title {
  font-size: 11px; font-weight: 600; color: var(--text-dim);
  padding: 6px 4px; text-transform: uppercase; letter-spacing: .5px;
}
.task-list { display: flex; flex-direction: column; gap: 2px; }

.task-item {
  padding: 7px 10px; border-radius: 6px; cursor: pointer; transition: all .15s;
}
.task-item:hover { background: var(--bg-card-hover); }
.task-item.active { background: var(--accent-bg); }

.task-item-title {
  font-size: 12px; font-weight: 500; color: var(--text-secondary);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.task-item.active .task-item-title { color: var(--accent); }

.task-item-info {
  display: flex; gap: 8px; font-size: 10px; color: var(--text-dim); margin-top: 2px;
}
.task-msg-count { color: var(--text-dim); }

.sidebar-footer {
  border-top: 1px solid var(--border); padding-top: 12px;
  display: flex; align-items: center; justify-content: space-between;
}
.user-info { display: flex; align-items: center; gap: 8px; }
.user-meta { display: flex; flex-direction: column; line-height: 1.3; }
.avatar { width: 32px; height: 32px; border-radius: 50%; background: var(--gradient); display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 700; flex-shrink: 0; color: #fff; }
.username { font-size: 13px; color: var(--text-secondary); }
.role-badge { font-size: 10px; color: var(--text-dim); }
.logout-btn { background: var(--bg-input); border: none; color: var(--text-muted); padding: 5px 10px; border-radius: 5px; font-size: 11px; cursor: pointer; }
.logout-btn:hover { background: var(--bg-card-hover); color: var(--danger); }

.main { flex: 1; overflow: hidden; }
</style>
