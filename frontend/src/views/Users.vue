<template>
  <div class="data-page-container">
    <!-- 头部 Hero Header -->
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-rbac">
          <el-icon><Lock /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">系统用户与角色权限管理 (RBAC)</h2>
          <p class="hero-desc">维护登录账号、多级权限角色（管理员/教师/学生）及教师档案身份绑定。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增系统用户
        </el-button>
        <el-button plain @click="load">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>
    </div>

    <!-- 角色说明卡片 -->
    <div class="roles-summary-bar">
      <div v-for="r in roles" :key="r.code" class="role-pill">
        <el-tag :type="roleTagType(r.code)" size="small" effect="dark">{{ r.name }}</el-tag>
        <span class="role-pill-desc">{{ r.description }}</span>
      </div>
    </div>

    <div class="panel-card">
      <div class="table-toolbar">
        <div class="toolbar-left">
          <span class="table-summary">共 <strong>{{ filteredUsers.length }}</strong> 个注册账号</span>
        </div>
        <div class="toolbar-right">
          <el-select v-model="roleFilter" placeholder="按角色筛选" clearable style="width: 170px">
            <el-option label="全部角色" value="" />
            <el-option label="教务管理员 (admin)" value="admin" />
            <el-option label="任课教师 (teacher)" value="teacher" />
            <el-option label="学生/只读 (student)" value="student" />
          </el-select>
          <el-input
            v-model="keyword"
            placeholder="搜索用户名 / 教师姓名..."
            prefix-icon="Search"
            clearable
            style="width: 240px"
          />
        </div>
      </div>

      <el-table :data="filteredUsers" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="username" label="登录用户名" width="160">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.username }}</strong>
            <el-tag v-if="row.id === store.user?.id" size="small" type="info" style="margin-left: 6px">当前用户</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="角色权限" width="150" align="center">
          <template #default="{ row }">
            <el-tag :type="roleTagType(row.role)">
              {{ roleName(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="关联教师档案" min-width="180">
          <template #default="{ row }">
            <span v-if="row.teacher_name" class="font-medium text-primary">
              <el-icon><User /></el-icon> {{ row.teacher_name }} (工号关联)
            </span>
            <span v-else class="text-secondary text-xs">未绑定教师</span>
          </template>
        </el-table-column>
        <el-table-column label="账号状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '正常启用' : '已停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="170" align="center">
          <template #default="{ row }">
            <span class="text-secondary text-xs">
              {{ (row.created_at || '').replace('T', ' ').slice(0, 19) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="管理操作" width="220" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="warning" plain @click="openResetPwd(row)">重置密码</el-button>
            <el-button
              size="small"
              :type="row.is_active ? 'danger' : 'success'"
              :disabled="row.id === store.user?.id"
              plain
              @click="toggleStatus(row)"
            >
              {{ row.is_active ? '停用' : '启用' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 用户创建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑用户信息' : '创建新用户'" width="480px">
      <el-form :model="form" label-width="90px" style="margin-top: 10px">
        <el-form-item label="登录账号" required>
          <el-input v-model="form.username" :disabled="!!form.id" placeholder="如 zhang 或 2022001" />
        </el-form-item>
        <el-form-item v-if="!form.id" label="初始密码" required>
          <el-input v-model="form.password" type="password" show-password placeholder="不少于6位" />
        </el-form-item>
        <el-form-item label="角色权限" required>
          <el-select v-model="form.role" style="width: 100%" @change="onRoleChange">
            <el-option label="教务管理员 (admin) - 全量权限" value="admin" />
            <el-option label="任课教师 (teacher) - 维护偏好/查课" value="teacher" />
            <el-option label="学生/只读 (student) - 查阅课表/导出" value="student" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.role === 'teacher'" label="绑定教师">
          <el-select v-model="form.teacher_id" clearable placeholder="选择教师档案绑定" style="width: 100%">
            <el-option
              v-for="t in teachers"
              :key="t.id"
              :label="`${t.name} (${t.department || '教师'})`"
              :value="t.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="formLoading" @click="onSaveUser">保存</el-button>
      </template>
    </el-dialog>

    <!-- 管理员重置用户密码弹窗 -->
    <el-dialog v-model="resetPwdVisible" title="重置用户登录密码" width="400px">
      <el-form label-width="90px">
        <el-form-item label="目标用户">
          <strong>{{ resetUserRow?.username }}</strong>
        </el-form-item>
        <el-form-item label="新密码" required>
          <el-input v-model="newPassword" type="password" show-password placeholder="输入新密码 (不少于6位)" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetPwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetLoading" @click="submitResetPassword">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Lock, Plus, Refresh, User,
} from '@element-plus/icons-vue'
import {
  createUser, deleteUser, listRoles, listTeachers, listUsers, updateUser,
} from '../api'
import http from '../api/http'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const users = ref([])
const roles = ref([])
const teachers = ref([])
const roleFilter = ref('')
const keyword = ref('')

const dialogVisible = ref(false)
const formLoading = ref(false)
const form = reactive({ id: 0, username: '', password: '', role: 'teacher', teacher_id: null })

const resetPwdVisible = ref(false)
const resetLoading = ref(false)
const resetUserRow = ref(null)
const newPassword = ref('')

const filteredUsers = computed(() => {
  let list = users.value
  if (roleFilter.value) {
    list = list.filter(u => u.role === roleFilter.value)
  }
  if (keyword.value.trim()) {
    const k = keyword.value.trim().toLowerCase()
    list = list.filter(u =>
      (u.username && u.username.toLowerCase().includes(k)) ||
      (u.teacher_name && u.teacher_name.toLowerCase().includes(k)),
    )
  }
  return list
})

function roleName(code) {
  const r = roles.value.find(item => item.code === code)
  return r ? r.name : code
}

function roleTagType(code) {
  if (code === 'admin') return 'danger'
  if (code === 'teacher') return 'primary'
  return 'success'
}

function onRoleChange(newRole) {
  if (newRole !== 'teacher') {
    form.teacher_id = null
  }
}

async function load() {
  try {
    const [uData, rData, tData] = await Promise.all([
      listUsers(),
      listRoles(),
      listTeachers(),
    ])
    users.value = uData
    roles.value = rData
    teachers.value = tData
  } catch (err) {
    console.error(err)
  }
}

function openDialog(row) {
  if (row) {
    Object.assign(form, {
      id: row.id,
      username: row.username,
      password: '',
      role: row.role,
      teacher_id: row.teacher_id || null,
    })
  } else {
    Object.assign(form, {
      id: 0,
      username: '',
      password: '',
      role: 'teacher',
      teacher_id: null,
    })
  }
  dialogVisible.value = true
}

async function onSaveUser() {
  if (!form.username) return ElMessage.warning('请输入用户名')
  if (!form.id && (!form.password || form.password.length < 6)) {
    return ElMessage.warning('初始密码不能少于6位')
  }
  formLoading.value = true
  try {
    if (form.id) {
      await updateUser(form.id, {
        role: form.role,
        teacher_id: form.teacher_id || null,
      })
      ElMessage.success('用户档案更新成功')
    } else {
      await createUser({
        username: form.username,
        password: form.password,
        role: form.role,
        teacher_id: form.teacher_id || null,
      })
      ElMessage.success('新用户创建成功')
    }
    dialogVisible.value = false
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  } finally {
    formLoading.value = false
  }
}

function openResetPwd(row) {
  resetUserRow.value = row
  newPassword.value = ''
  resetPwdVisible.value = true
}

async function submitResetPassword() {
  if (!newPassword.value || newPassword.value.length < 6) {
    return ElMessage.warning('新密码不能少于6位')
  }
  resetLoading.value = true
  try {
    await updateUser(resetUserRow.value.id, { password: newPassword.value })
    ElMessage.success(`用户「${resetUserRow.value.username}」的密码已重置`)
    resetPwdVisible.value = false
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '重置失败')
  } finally {
    resetLoading.value = false
  }
}

async function toggleStatus(row) {
  const actionText = row.is_active ? '停用' : '启用'
  await ElMessageBox.confirm(`确认${actionText}用户「${row.username}」？`, '提示', { type: 'warning' })
  try {
    if (row.is_active) {
      await deleteUser(row.id)
    } else {
      await updateUser(row.id, { is_active: true })
    }
    ElMessage.success(`已${actionText}`)
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  }
}

onMounted(load)
</script>

<style scoped>
.data-page-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-hero-header {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.hero-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.hero-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}

.icon-rbac {
  background: linear-gradient(135deg, #475569 0%, #1e293b 100%);
  box-shadow: 0 4px 10px rgba(71, 85, 105, 0.25);
}

.hero-title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
}

.hero-desc {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--text-secondary, #64748b);
}

.hero-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.primary-btn {
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
  font-weight: 600;
}

.roles-summary-bar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.role-pill {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 8px;
  padding: 8px 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 200px;
}

.role-pill-desc {
  font-size: 12px;
  color: var(--text-secondary);
}

.panel-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}

.toolbar-right {
  display: flex;
  gap: 10px;
}

.table-summary {
  font-size: 13px;
  color: var(--text-secondary);
}

.table-summary strong {
  color: #2563eb;
  font-size: 15px;
}

.text-primary { color: #2563eb; }
.text-secondary { color: var(--text-secondary, #64748b); }
.text-xs { font-size: 12px; }
</style>
