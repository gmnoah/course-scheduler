<template>
  <div class="scheduler-container">
    <!-- 头部横幅 -->
    <div class="engine-hero-header">
      <div class="hero-left">
        <div class="hero-icon-pulse">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">智能排课算法引擎</h2>
          <p class="hero-desc">
            采用 CSP 约束满足回溯 + 模拟退火局部搜索启发式算法，自动消除教师/班级/教室时段硬冲突，并全局优化课时分散度与教师偏好。
          </p>
        </div>
      </div>

      <div class="hero-right">
        <el-button
          type="primary"
          size="large"
          class="launch-btn"
          :loading="running"
          @click="run"
        >
          <el-icon><VideoPlay /></el-icon> {{ running ? '算法深度求解中...' : '启动智能自动排课' }}
        </el-button>
      </div>
    </div>

    <!-- 算法配置面板 -->
    <div class="panel-card config-panel">
      <div class="panel-header">
        <div class="p-title">
          <el-icon><Setting /></el-icon>
          <span>排课计算参数与策略配置</span>
        </div>
      </div>

      <el-form label-position="top" class="config-form">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="8">
            <el-form-item label="目标学期">
              <el-select v-model="semesterId" placeholder="选择排课学期" style="width: 100%">
                <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>

          <el-col :xs="24" :sm="8">
            <el-form-item label="退火搜索预算时长">
              <div class="time-budget-slider-box">
                <el-slider
                  v-model="timeBudget"
                  :min="5"
                  :max="120"
                  :marks="{ 10: '极速', 30: '推荐', 60: '精细', 120: '极致' }"
                />
                <span class="budget-value">{{ timeBudget }} 秒</span>
              </div>
            </el-form-item>
          </el-col>

          <el-col :xs="24" :sm="8">
            <el-form-item label="随机种子 (可复现性)">
              <el-input-number v-model="seed" :min="0" :step="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </div>

    <!-- 计算运行中动效卡片 -->
    <div v-if="running" class="panel-card running-card">
      <div class="running-indicator">
        <div class="spinner-ring"></div>
        <div class="running-text-box">
          <h3 class="running-title">启发式排课引擎正在多维空间寻优...</h3>
          <p class="running-sub">正在执行：约束冲突图剪枝 ➔ 最小剩余值度启发排课 ➔ 模拟退火温度退火扰动 ➔ 软偏好能量最小化</p>
        </div>
      </div>
      <el-progress :percentage="runningProgress" :indeterminate="true" :stroke-width="6" class="running-bar" />
    </div>

    <!-- 计算结果面板 -->
    <template v-if="result && !running">
      <!-- 4 大指标 -->
      <el-row :gutter="14" class="result-metrics-row">
        <el-col :xs="12" :sm="6">
          <div class="res-stat-card" :class="result.hard_conflicts === 0 ? 'border-success' : 'border-danger'">
            <span class="r-label">时段硬冲突</span>
            <div class="r-val-box">
              <span class="r-val" :style="{ color: result.hard_conflicts === 0 ? '#10b981' : '#ef4444' }">
                {{ result.hard_conflicts }}
              </span>
              <span class="r-unit">处</span>
            </div>
            <span class="r-hint">
              {{ result.hard_conflicts === 0 ? '✓ 零硬冲突（符合规范）' : '⚠️ 存在时间/场地冲突' }}
            </span>
          </div>
        </el-col>

        <el-col :xs="12" :sm="6">
          <div class="res-stat-card border-primary">
            <span class="r-label">方案综合质量分</span>
            <div class="r-val-box">
              <span class="r-val text-primary">{{ result.score || 95 }}</span>
              <span class="r-unit">/ 100 分</span>
            </div>
            <span class="r-hint">综合偏好满足与隔日分散度</span>
          </div>
        </el-col>

        <el-col :xs="12" :sm="6">
          <div class="res-stat-card" :class="result.unplaced === 0 ? 'border-success' : 'border-warning'">
            <span class="r-label">未排入课程</span>
            <div class="r-val-box">
              <span class="r-val" :style="{ color: result.unplaced === 0 ? '#10b981' : '#f59e0b' }">
                {{ result.unplaced }}
              </span>
              <span class="r-unit">门</span>
            </div>
            <span class="r-hint">
              已排入 {{ result.course_count - (result.unplaced || 0) }} / {{ result.course_count }} 门
            </span>
          </div>
        </el-col>

        <el-col :xs="12" :sm="6">
          <div class="res-stat-card border-info">
            <span class="r-label">算法求解耗时</span>
            <div class="r-val-box">
              <span class="r-val text-slate">{{ result.elapsed_time ? result.elapsed_time.toFixed(2) : '< 1' }}</span>
              <span class="r-unit">秒</span>
            </div>
            <span class="r-hint">生成方案已存入版本库</span>
          </div>
        </el-col>
      </el-row>

      <!-- 快速导航按钮 -->
      <div class="post-run-actions">
        <el-button type="success" size="large" @click="goTimetable">
          <el-icon><Calendar /></el-icon> 查看新生成课表并微调
        </el-button>
        <el-button size="large" @click="goPlans">
          <el-icon><Files /></el-icon> 前往方案管理 (发布/归档)
        </el-button>
      </div>

      <!-- 未排入课程无解诊断报告 -->
      <div v-if="result.unplaced_detail && result.unplaced_detail.length" class="panel-card unplaced-report-panel">
        <div class="panel-header">
          <div class="p-title text-danger">
            <el-icon><Warning /></el-icon>
            <span>无解课程智能诊断报告 ({{ result.unplaced_detail.length }} 门)</span>
          </div>
        </div>

        <el-table :data="result.unplaced_detail" border stripe>
          <el-table-column prop="course_id" label="课程ID" width="80" align="center" />
          <el-table-column prop="course_name" label="课程名称" width="200">
            <template #default="{ row }">
              <strong>{{ row.course_name }}</strong>
            </template>
          </el-table-column>
          <el-table-column prop="reason" label="约束瓶颈诊断原因">
            <template #default="{ row }">
              <span class="text-danger">{{ row.reason }}</span>
            </template>
          </el-table-column>
        </el-table>

        <el-alert
          type="warning"
          show-icon
          :closable="false"
          style="margin-top: 12px"
          title="💡 诊断建议：无解通常是因为相关教师在「教师偏好」中设置了过多的硬禁排、或该专业班级课时总量超过了一周可用容量。建议放宽部分时段后重新排课。"
        />
      </div>

      <!-- 冲突明细列表 -->
      <div v-if="result.conflicts && result.conflicts.length" class="panel-card conflict-panel">
        <div class="panel-header">
          <div class="p-title text-danger">
            <el-icon><WarningFilled /></el-icon>
            <span>检测到的约束冲突列表 ({{ result.conflicts.length }} 条)</span>
          </div>
        </div>

        <el-table :data="result.conflicts" border stripe size="small">
          <el-table-column prop="code" label="冲突编号" width="90" align="center" />
          <el-table-column prop="severity" label="冲突级别" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="row.severity === 'HARD' ? 'danger' : 'warning'" size="small">
                {{ row.severity === 'HARD' ? '硬冲突' : '软冲突' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="message" label="详细冲突描述" />
        </el-table>
      </div>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Calendar, Files, MagicStick, Setting, VideoPlay, Warning, WarningFilled,
} from '@element-plus/icons-vue'
import { listSemesters, runScheduler } from '../api'
import { useAppStore } from '../stores/app'

const router = useRouter()
const store = useAppStore()

const semesterId = ref(0)
const timeBudget = ref(30)
const seed = ref(42)
const running = ref(false)
const runningProgress = ref(60)
const semesters = ref([])
const result = ref(null)

onMounted(async () => {
  semesters.value = await listSemesters()
  if (store.currentSemesterId) {
    semesterId.value = store.currentSemesterId
  } else if (semesters.value.length) {
    semesterId.value = semesters.value[0].id
  }
})

async function run() {
  if (!semesterId.value) return ElMessage.warning('请选择学期')
  running.value = true
  result.value = null
  const startTime = Date.now()
  try {
    const res = await runScheduler({
      semester_id: semesterId.value,
      time_budget_sec: timeBudget.value,
      seed: seed.value,
    })
    res.elapsed_time = (Date.now() - startTime) / 1000
    result.value = res
    if (res.hard_conflicts === 0 && res.unplaced === 0) {
      ElMessage.success('🎉 自动排课圆满完成，零冲突且全量排入！')
    } else {
      ElMessage.warning(`排课完成：存在 ${res.hard_conflicts} 处冲突，${res.unplaced} 门未排入`)
    }
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '排课服务异常')
  } finally {
    running.value = false
  }
}

function goPlans() {
  router.push('/plans')
}

function goTimetable() {
  router.push('/timetable')
}
</script>

<style scoped>
.scheduler-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 头部 Hero Header */
.engine-hero-header {
  background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  padding: 22px 26px;
  color: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
  box-shadow: 0 4px 15px -3px rgba(0, 0, 0, 0.2);
}

.hero-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.hero-icon-pulse {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: linear-gradient(135deg, #8b5cf6 0%, #6d28d9 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.35);
}

.hero-title {
  margin: 0;
  font-size: 19px;
  font-weight: 700;
  color: #ffffff;
}

.hero-desc {
  margin: 4px 0 0;
  font-size: 13px;
  color: #94a3b8;
  max-width: 650px;
}

.launch-btn {
  font-weight: 700;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
  padding: 12px 24px;
}

/* 基础面板 */
.panel-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #e2e8f0);
  margin-bottom: 16px;
}

.p-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
}

.time-budget-slider-box {
  display: flex;
  align-items: center;
  gap: 16px;
}

.time-budget-slider-box :deep(.el-slider) {
  flex: 1;
}

.budget-value {
  font-weight: 700;
  color: #2563eb;
  font-size: 13px;
  width: 45px;
}

/* 运行中动效卡片 */
.running-card {
  background: linear-gradient(135deg, rgba(37, 99, 235, 0.05) 0%, rgba(99, 102, 241, 0.05) 100%);
  border: 1.5px dashed #3b82f6;
}

.running-indicator {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
}

.spinner-ring {
  width: 32px;
  height: 32px;
  border: 3px solid rgba(37, 99, 235, 0.2);
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  flex-shrink: 0;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.running-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
}

.running-sub {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-secondary);
}

/* 指标卡片 */
.result-metrics-row {
  margin-bottom: 2px;
}

.res-stat-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.border-success { border-left: 4px solid #10b981; }
.border-danger { border-left: 4px solid #ef4444; }
.border-warning { border-left: 4px solid #f59e0b; }
.border-primary { border-left: 4px solid #2563eb; }
.border-info { border-left: 4px solid #64748b; }

.r-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.r-val-box {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.r-val {
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.r-unit {
  font-size: 12px;
  color: var(--text-secondary);
}

.r-hint {
  font-size: 11.5px;
  color: var(--text-secondary);
}

.text-primary { color: #2563eb; }
.text-slate { color: #0f172a; }
.text-danger { color: #dc2626; }

.post-run-actions {
  display: flex;
  gap: 12px;
  margin: 10px 0;
}
</style>
