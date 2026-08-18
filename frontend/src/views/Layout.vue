<template>
  <el-container class="layout" :class="{ 'is-mobile': isMobile }">
    <!-- 桌面端侧边栏 -->
    <el-aside v-if="!isMobile" width="240px" class="aside">
      <!-- 品牌 Logo -->
      <div class="brand-container" @click="router.push('/')">
        <AppLogo :size="34" :fontSize="15" title="院系排课系统" subtitle="ACADEMIC SCHEDULER" />
      </div>

      <!-- 角色标签提示 -->
      <div class="user-role-badge">
        <el-tag :type="roleTagType" size="small" effect="dark">
          {{ roleDisplayName }}
        </el-tag>
        <span class="role-hint-name">{{ userDisplayName }}</span>
      </div>

      <!-- 导航菜单 -->
      <el-menu
        :default-active="$route.path"
        router
        background-color="#0f172a"
        text-color="#94a3b8"
        active-text-color="#ffffff"
        class="aside-menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <span>工作台</span>
        </el-menu-item>

        <!-- 基础数据 (仅管理员可见) -->
        <el-sub-menu v-if="isAdmin" index="masters">
          <template #title>
            <el-icon><DataBoard /></el-icon>
            <span>基础数据</span>
          </template>
          <el-menu-item index="/teachers">教师管理</el-menu-item>
          <el-menu-item index="/classes">班级管理</el-menu-item>
          <el-menu-item index="/classrooms">教室管理</el-menu-item>
          <el-menu-item index="/courses">课程管理</el-menu-item>
          <el-menu-item index="/semesters">学期管理</el-menu-item>
        </el-sub-menu>

        <!-- 排课规则 (管理员与教师可见) -->
        <el-sub-menu v-if="isAdmin || isTeacher" index="rules">
          <template #title>
            <el-icon><SetUp /></el-icon>
            <span>排课规则</span>
          </template>
          <el-menu-item v-if="isAdmin" index="/global-blackouts">全局禁排</el-menu-item>
          <el-menu-item v-if="isAdmin" index="/week-blackouts">周禁排</el-menu-item>
          <el-menu-item index="/preferences">教师偏好</el-menu-item>
        </el-sub-menu>

        <!-- 核心业务 -->
        <el-menu-item v-if="isAdmin" index="/scheduler">
          <el-icon><MagicStick /></el-icon>
          <span>自动排课</span>
        </el-menu-item>

        <el-menu-item index="/timetable">
          <el-icon><Calendar /></el-icon>
          <span>课表查询与微调</span>
        </el-menu-item>

        <el-menu-item v-if="isAdmin" index="/plans">
          <el-icon><Files /></el-icon>
          <span>方案管理</span>
        </el-menu-item>

        <el-menu-item index="/reports">
          <el-icon><TrendCharts /></el-icon>
          <span>统计报表</span>
        </el-menu-item>

        <!-- 权限与用户管理 (仅管理员) -->
        <el-menu-item v-if="isAdmin" index="/users">
          <el-icon><Lock /></el-icon>
          <span>用户与权限</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <!-- 移动端侧边抽屉菜单 -->
    <el-drawer
      v-else
      v-model="mobileDrawerOpen"
      direction="ltr"
      size="260px"
      :with-header="false"
      class="mobile-drawer"
    >
      <div class="brand-container" @click="mobileDrawerOpen = false; router.push('/')">
        <AppLogo :size="32" :fontSize="14" title="院系排课系统" subtitle="ACADEMIC SCHEDULER" />
      </div>

      <div class="user-role-badge">
        <el-tag :type="roleTagType" size="small" effect="dark">
          {{ roleDisplayName }}
        </el-tag>
        <span class="role-hint-name">{{ userDisplayName }}</span>
      </div>

      <el-menu
        :default-active="$route.path"
        router
        background-color="#0f172a"
        text-color="#94a3b8"
        active-text-color="#ffffff"
        class="aside-menu"
        @select="mobileDrawerOpen = false"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <span>工作台</span>
        </el-menu-item>
        <el-sub-menu v-if="isAdmin" index="masters">
          <template #title><el-icon><DataBoard /></el-icon><span>基础数据</span></template>
          <el-menu-item index="/teachers">教师管理</el-menu-item>
          <el-menu-item index="/classes">班级管理</el-menu-item>
          <el-menu-item index="/classrooms">教室管理</el-menu-item>
          <el-menu-item index="/courses">课程管理</el-menu-item>
          <el-menu-item index="/semesters">学期管理</el-menu-item>
        </el-sub-menu>
        <el-sub-menu v-if="isAdmin || isTeacher" index="rules">
          <template #title><el-icon><SetUp /></el-icon><span>排课规则</span></template>
          <el-menu-item v-if="isAdmin" index="/global-blackouts">全局禁排</el-menu-item>
          <el-menu-item v-if="isAdmin" index="/week-blackouts">周禁排</el-menu-item>
          <el-menu-item index="/preferences">教师偏好</el-menu-item>
        </el-sub-menu>
        <el-menu-item v-if="isAdmin" index="/scheduler">
          <el-icon><MagicStick /></el-icon><span>自动排课</span>
        </el-menu-item>
        <el-menu-item index="/timetable">
          <el-icon><Calendar /></el-icon><span>课表查询与微调</span>
        </el-menu-item>
        <el-menu-item v-if="isAdmin" index="/plans">
          <el-icon><Files /></el-icon><span>方案管理</span>
        </el-menu-item>
        <el-menu-item index="/reports">
          <el-icon><TrendCharts /></el-icon><span>统计报表</span>
        </el-menu-item>
        <el-menu-item v-if="isAdmin" index="/users">
          <el-icon><Lock /></el-icon><span>用户与权限</span>
        </el-menu-item>
      </el-menu>
    </el-drawer>

    <!-- 主体区域 -->
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <!-- 移动端汉堡菜单按钮 -->
          <el-button
            v-if="isMobile"
            type="text"
            class="mobile-menu-btn"
            @click="mobileDrawerOpen = true"
          >
            <el-icon :size="20"><Expand /></el-icon>
          </el-button>
          <div class="page-title">{{ $route.meta.title }}</div>
        </div>

        <div class="header-right">
          <!-- 学期切换下拉 -->
          <el-select
            v-model="store.currentSemesterId"
            placeholder="选择学期"
            class="semester-select"
            @change="onSemesterChange"
          >
            <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>

          <!-- 深色 / 浅色模式切换按钮 -->
          <el-tooltip :content="store.isDark ? '切换至浅色模式' : '切换至深色模式'" placement="bottom">
            <el-button
              circle
              class="theme-toggle-btn"
              @click="store.toggleTheme()"
            >
              <el-icon :size="16">
                <Moon v-if="!store.isDark" />
                <Sunny v-else />
              </el-icon>
            </el-button>
          </el-tooltip>

          <!-- 用户头像与下拉菜单 -->
          <el-dropdown @command="onCommand">
            <span class="user-dropdown-btn">
              <el-avatar :size="28" style="background-color: #2563eb; color: #fff">
                {{ (store.user?.username || 'U').slice(0, 1).toUpperCase() }}
              </el-avatar>
              <span v-if="!isMobile" class="header-username">{{ userDisplayName }}</span>
              <el-tag :type="roleTagType" size="small" style="margin-left: 4px">
                {{ roleDisplayName }}
              </el-tag>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="password">修改密码</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>

    <!-- 修改个人密码弹窗 -->
    <el-dialog v-model="pwdVisible" title="修改登录密码" width="400px">
      <el-form label-width="80px">
        <el-form-item label="原密码" required>
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码" required>
          <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="不少于6位" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="submitChangePassword">保存</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Calendar, DataBoard, Expand, Files, Lock, MagicStick, Moon, Odometer, SetUp, Sunny, TrendCharts,
} from '@element-plus/icons-vue'
import http from '../api/http'
import { listSemesters } from '../api'
import { useAppStore } from '../stores/app'
import AppLogo from '../components/AppLogo.vue'

const router = useRouter()
const store = useAppStore()
const semesters = ref([])

const mobileDrawerOpen = ref(false)
const isMobile = ref(window.innerWidth < 768)

const pwdVisible = ref(false)
const pwdLoading = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '' })

const userRole = computed(() => store.user?.role || 'viewer')
const isAdmin = computed(() => userRole.value === 'admin')
const isTeacher = computed(() => userRole.value === 'teacher')
const isStudent = computed(() => userRole.value === 'student' || userRole.value === 'viewer')

const roleDisplayName = computed(() => {
  if (isAdmin.value) return '管理员'
  if (isTeacher.value) return '任课教师'
  return '学生/访客'
})

const roleTagType = computed(() => {
  if (isAdmin.value) return 'danger'
  if (isTeacher.value) return 'primary'
  return 'success'
})

const userDisplayName = computed(() => {
  if (store.user?.teacher_name) {
    return `${store.user.teacher_name} (${store.user.username})`
  }
  return store.user?.username || '未登录'
})

function handleResize() {
  isMobile.value = window.innerWidth < 768
}

onMounted(async () => {
  store.initTheme()
  window.addEventListener('resize', handleResize)
  try {
    semesters.value = await listSemesters()
    if (!store.currentSemesterId && semesters.value.length) {
      store.setSemester(semesters.value[0].id)
    }
  } catch (e) {
    console.error(e)
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
})

function onSemesterChange(id) {
  store.setSemester(id)
  ElMessage.success('已切换学期')
}

function onCommand(cmd) {
  if (cmd === 'logout') {
    store.logout()
    router.push('/login')
  } else if (cmd === 'password') {
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdVisible.value = true
  }
}

async function submitChangePassword() {
  if (!pwdForm.old_password || !pwdForm.new_password) {
    ElMessage.warning('请填写原密码与新密码')
    return
  }
  if (pwdForm.new_password.length < 6) {
    ElMessage.warning('新密码长度不能少于6位')
    return
  }
  pwdLoading.value = true
  try {
    await http.post('/auth/change-password', pwdForm)
    ElMessage.success('密码修改成功')
    pwdVisible.value = false
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '密码修改失败')
  } finally {
    pwdLoading.value = false
  }
}
</script>

<style scoped>
.layout {
  height: 100vh;
}

.aside {
  background: var(--aside-bg, #0f172a);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-color, #1e293b);
  transition: background-color 0.25s ease;
}

.brand-container {
  padding: 18px 20px;
  cursor: pointer;
  border-bottom: 1px solid var(--border-color, #1e293b);
  transition: background-color 0.2s ease;
}

.brand-container:hover {
  background-color: rgba(255, 255, 255, 0.05);
}

.user-role-badge {
  padding: 10px 20px;
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(30, 41, 59, 0.6);
  border-bottom: 1px solid var(--border-color, #334155);
}

.role-hint-name {
  color: #cbd5e1;
  font-size: 12px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.aside-menu {
  border-right: none;
  flex: 1;
  overflow-y: auto;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--header-bg, #ffffff);
  border-bottom: 1px solid var(--border-color, #e2e8f0);
  padding: 0 20px;
  height: 60px;
  transition: background-color 0.25s ease;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mobile-menu-btn {
  padding: 4px;
  color: var(--text-primary);
}

.page-title {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-primary);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.semester-select {
  width: 170px;
}

@media (max-width: 600px) {
  .semester-select {
    width: 110px;
  }
}

.theme-toggle-btn {
  background: transparent;
  border-color: var(--border-color);
  color: var(--text-primary);
}

.user-dropdown-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  padding: 4px 6px;
  border-radius: 6px;
  transition: background-color 0.15s;
}

.user-dropdown-btn:hover {
  background-color: var(--bg-tertiary);
}

.header-username {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.main {
  background: var(--bg-secondary, #f8fafc);
  padding: 20px;
  overflow-y: auto;
  transition: background-color 0.25s ease;
}

:deep(.mobile-drawer .el-drawer__body) {
  padding: 0;
  background: var(--aside-bg, #0f172a);
}
</style>
