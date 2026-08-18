<template>
  <div class="plans-container">
    <!-- 头部 Hero Header -->
    <div class="plans-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge">
          <el-icon><Files /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">排课方案版本库与发布管理</h2>
          <p class="hero-desc">管理多次算法运行生成的不同排课方案。发布后将作为全校正式课表向师生公开。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-select
          v-model="semesterId"
          placeholder="选择学期"
          style="width: 180px"
          @change="load"
        >
          <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button type="primary" class="launch-btn" @click="goScheduler">
          <el-icon><MagicStick /></el-icon> 生成新方案
        </el-button>
      </div>
    </div>

    <!-- 方案列表表格卡片 -->
    <div class="panel-card">
      <el-table :data="rows" border stripe class="plans-table">
        <el-table-column prop="id" label="方案编号" width="95" align="center">
          <template #default="{ row }">
            <span class="font-mono text-secondary">#{{ row.id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="name" label="方案名称" min-width="180">
          <template #default="{ row }">
            <div class="plan-name-cell">
              <strong>{{ row.name }}</strong>
              <el-tag
                v-if="row.status === 'PUBLISHED'"
                type="success"
                size="small"
                effect="dark"
                class="current-badge"
              >
                当前正式课表
              </el-tag>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="质量评分" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="row.score >= 90 ? 'success' : row.score >= 70 ? 'warning' : 'danger'" size="small">
              {{ row.score }} 分
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="hard_conflicts" label="硬冲突" width="100" align="center">
          <template #default="{ row }">
            <span :class="row.hard_conflicts === 0 ? 'text-emerald font-bold' : 'text-danger font-bold'">
              {{ row.hard_conflicts === 0 ? '0 (无)' : `${row.hard_conflicts} 处` }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="unplaced" label="未排课程" width="100" align="center">
          <template #default="{ row }">
            <span :class="row.unplaced === 0 ? 'text-emerald font-bold' : 'text-warning font-bold'">
              {{ row.unplaced === 0 ? '0 门' : `${row.unplaced} 门` }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="发布状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">
              {{ statusMap[row.status]?.label || row.status }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="生成时间" width="170" align="center">
          <template #default="{ row }">
            <span class="text-secondary text-xs">
              {{ (row.created_at || '').replace('T', ' ').slice(0, 19) }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="管理操作" width="240" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              size="small"
              type="success"
              :disabled="row.status === 'PUBLISHED'"
              @click="onPublish(row)"
            >
              正式发布
            </el-button>
            <el-button size="small" type="primary" plain @click="goTimetable(row.id)">
              查阅课表
            </el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Files, MagicStick } from '@element-plus/icons-vue'
import {
  deletePlan, listPlans, listSemesters, publishPlan,
} from '../api'
import { useAppStore } from '../stores/app'

const router = useRouter()
const store = useAppStore()
const semesters = ref([])
const semesterId = ref(0)
const rows = ref([])

const statusMap = {
  DRAFT: { label: '草稿', type: 'info' },
  PUBLISHED: { label: '已发布', type: 'success' },
  ARCHIVED: { label: '历史归档', type: 'warning' },
}

async function load() {
  rows.value = await listPlans(semesterId.value || undefined)
}

async function onPublish(row) {
  await ElMessageBox.confirm(
    `确认将方案「${row.name}」发布为全校正式课表？发布后将成为师生默认查询课表，其它已发布方案将自动转为历史归档。`,
    '发布确认',
    { type: 'warning', confirmButtonText: '确认发布', cancelButtonText: '取消' },
  )
  await publishPlan(row.id)
  ElMessage.success('方案已成功发布为正式课表！')
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除方案「${row.name}」？此操作不可恢复。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除',
    cancelButtonText: '取消',
  })
  await deletePlan(row.id)
  ElMessage.success('方案已成功删除')
  load()
}

function goScheduler() {
  router.push('/scheduler')
}

function goTimetable(planId) {
  if (planId) localStorage.setItem('planId', planId)
  router.push('/timetable')
}

onMounted(async () => {
  semesters.value = await listSemesters()
  semesterId.value = store.currentSemesterId || semesters.value[0]?.id || 0
  await load()
})
</script>

<style scoped>
.plans-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.plans-hero-header {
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
  background: linear-gradient(135deg, #059669 0%, #047857 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
  box-shadow: 0 4px 10px rgba(5, 150, 105, 0.25);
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

.launch-btn {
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

.plan-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.current-badge {
  font-weight: 600;
}

.text-emerald { color: #10b981; }
.text-danger { color: #ef4444; }
.text-warning { color: #f59e0b; }
.text-secondary { color: var(--text-secondary, #64748b); }
.text-xs { font-size: 12px; }
</style>
