<template>
  <div class="login-page">
    <div class="login-background-shapes">
      <div class="shape shape-1"></div>
      <div class="shape shape-2"></div>
    </div>

    <el-card class="login-card">
      <div class="logo-header">
        <AppLogo
          :size="48"
          :fontSize="20"
          title="高校智能排课系统"
          subtitle="UNIVERSITY SMART COURSE SCHEDULER"
          textColor="#0f172a"
          subTextColor="#64748b"
        />
      </div>

      <el-form @submit.prevent="onLogin" style="margin-top: 24px">
        <el-form-item>
          <el-input
            v-model="form.username"
            placeholder="用户名 / 工号"
            size="large"
            :prefix-icon="User"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            size="large"
            :prefix-icon="Lock"
            show-password
            @keyup.enter="onLogin"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          class="login-btn"
          :loading="loading"
          @click="onLogin"
        >
          登 录 系 统
        </el-button>
      </el-form>

      <!-- 快速演示登录通道 -->
      <div class="demo-accounts-box">
        <div class="demo-title">一键体验快捷账号：</div>
        <div class="demo-buttons">
          <el-button size="small" type="danger" plain @click="quickLogin('admin', 'admin123')">
            管理员 (admin)
          </el-button>
          <el-button size="small" type="primary" plain @click="quickLogin('zhang', '123456')">
            教师 (张老师)
          </el-button>
          <el-button size="small" type="success" plain @click="quickLogin('student1', '123456')">
            学生/访客
          </el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { login } from '../api'
import { useAppStore } from '../stores/app'
import AppLogo from '../components/AppLogo.vue'

const router = useRouter()
const store = useAppStore()
const loading = ref(false)
const form = reactive({ username: 'admin', password: 'admin123' })

async function onLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const data = await login(form)
    localStorage.setItem('token', data.access_token)
    store.setUser(data.user)
    ElMessage.success(`欢迎回来，${data.user.teacher_name || data.user.username}！`)
    router.push('/')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '登录失败，请检查账号密码')
  } finally {
    loading.value = false
  }
}

function quickLogin(username, password) {
  form.username = username
  form.password = password
  onLogin()
}
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 10% 20%, #1e293b 0%, #0f172a 90%);
  position: relative;
  overflow: hidden;
}

.login-background-shapes .shape {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.25;
  pointer-events: none;
}

.shape-1 {
  width: 500px;
  height: 500px;
  background: #3b82f6;
  top: -100px;
  right: -100px;
}

.shape-2 {
  width: 400px;
  height: 400px;
  background: #10b981;
  bottom: -80px;
  left: -80px;
}

.login-card {
  width: 420px;
  padding: 16px 12px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3), 0 10px 10px -5px rgba(0, 0, 0, 0.2);
  background: #ffffff;
  position: relative;
  z-index: 10;
}

.logo-header {
  display: flex;
  justify-content: center;
  padding-bottom: 8px;
}

.login-btn {
  width: 100%;
  margin-top: 6px;
  font-weight: 600;
  letter-spacing: 0.05em;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
}

.demo-accounts-box {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #f1f5f9;
}

.demo-title {
  font-size: 12px;
  color: #64748b;
  margin-bottom: 8px;
  text-align: center;
}

.demo-buttons {
  display: flex;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
