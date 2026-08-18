<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-semester">
          <el-icon><Calendar /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">学年学期与教学日历</h2>
          <p class="hero-desc">维护学年学期时间跨度、总教学周数以及标准节次时刻表（早中晚节次定义）。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增学期
        </el-button>
      </div>
    </div>

    <div class="panel-card">
      <el-table :data="rows" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="name" label="学期名称" min-width="180">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
            <el-tag
              v-if="row.id === store.currentSemesterId"
              type="success"
              size="small"
              effect="dark"
              style="margin-left: 8px"
            >
              当前学期
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="start_date" label="开学日期" width="130" align="center" />
        <el-table-column prop="end_date" label="结束日期" width="130" align="center" />
        <el-table-column prop="total_weeks" label="教学总周数" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" type="info">{{ row.total_weeks }} 周</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="学期状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 'ACTIVE' ? 'success' : 'info'" size="small">
              {{ row.status === 'ACTIVE' ? '进行中' : '已归档' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑学期' : '新增学期'" width="580px">
      <el-form :model="form" label-width="95px" style="margin-top: 10px">
        <el-form-item label="学期名称" required>
          <el-input v-model="form.name" placeholder="如 2025-2026学年第一学期" />
        </el-form-item>
        <el-row :gutter="14">
          <el-col :span="12">
            <el-form-item label="开学日期">
              <el-date-picker v-model="form.start_date" type="date" style="width:100%" placeholder="选择开学日期" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="结束日期">
              <el-date-picker v-model="form.end_date" type="date" style="width:100%" placeholder="选择结束日期" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="教学总周数">
          <el-input-number v-model="form.total_weeks" :min="1" :max="40" style="width:100%" />
        </el-form-item>
        <el-form-item label="节次时刻表">
          <div style="width:100%">
            <div
              v-for="(p, i) in form.periods"
              :key="i"
              style="display:flex; gap:8px; margin-bottom:8px; align-items:center"
            >
              <span style="width:55px; font-weight:600">第{{ p.period_no }}节</span>
              <el-time-select v-model="p.start_time" start="06:00" step="00:05" end="23:59" style="width:110px" />
              <span>~</span>
              <el-time-select v-model="p.end_time" start="06:00" step="00:05" end="23:59" style="width:110px" />
              <el-select v-model="p.section" style="width:100px">
                <el-option label="上午" value="MORNING" />
                <el-option label="下午" value="AFTERNOON" />
                <el-option label="晚上" value="EVENING" />
              </el-select>
            </div>
            <el-button size="small" plain @click="addPeriod">+ 添加节次</el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存学期</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Calendar, Plus } from '@element-plus/icons-vue'
import {
  createSemester, deleteSemester, listSemesters, updateSemester,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const rows = ref([])
const dialogVisible = ref(false)
const form = reactive({ id: 0, name: '', start_date: '', end_date: '', total_weeks: 18, periods: [] })

const defaultPeriods = [
  { period_no: 1, start_time: '08:00', end_time: '08:45', section: 'MORNING' },
  { period_no: 2, start_time: '08:50', end_time: '09:35', section: 'MORNING' },
  { period_no: 3, start_time: '10:00', end_time: '10:45', section: 'MORNING' },
  { period_no: 4, start_time: '10:50', end_time: '11:35', section: 'MORNING' },
  { period_no: 5, start_time: '14:00', end_time: '14:45', section: 'AFTERNOON' },
  { period_no: 6, start_time: '14:50', end_time: '15:35', section: 'AFTERNOON' },
  { period_no: 7, start_time: '16:00', end_time: '16:45', section: 'AFTERNOON' },
  { period_no: 8, start_time: '16:50', end_time: '17:35', section: 'AFTERNOON' },
  { period_no: 9, start_time: '19:00', end_time: '19:45', section: 'EVENING' },
  { period_no: 10, start_time: '19:50', end_time: '20:35', section: 'EVENING' },
]

async function load() {
  rows.value = await listSemesters()
}

function addPeriod() {
  const nextNo = (form.periods.length ? form.periods[form.periods.length - 1].period_no : 0) + 1
  form.periods.push({ period_no: nextNo, start_time: '08:00', end_time: '08:45', section: 'MORNING' })
}

function openDialog(row) {
  if (row) {
    Object.assign(form, {
      ...row,
      periods: row.periods ? JSON.parse(JSON.stringify(row.periods)) : [...defaultPeriods],
    })
  } else {
    Object.assign(form, {
      id: 0,
      name: '',
      start_date: '',
      end_date: '',
      total_weeks: 18,
      periods: JSON.parse(JSON.stringify(defaultPeriods)),
    })
  }
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入学期名称')
  const payload = {
    ...form,
    start_date: form.start_date ? String(form.start_date).slice(0, 10) : undefined,
    end_date: form.end_date ? String(form.end_date).slice(0, 10) : undefined,
  }
  if (form.id) {
    await updateSemester(form.id, payload)
  } else {
    await createSemester(payload)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除学期「${row.name}」？`, '提示', { type: 'warning' })
  await deleteSemester(row.id)
  ElMessage.success('已删除')
  load()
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

.icon-semester {
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
  box-shadow: 0 4px 10px rgba(59, 130, 246, 0.25);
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

.panel-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.text-primary { color: #2563eb; }
</style>
