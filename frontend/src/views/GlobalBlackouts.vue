<template>
  <div class="blackouts-container">
    <!-- 头部 Hero Header -->
    <div class="blackout-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge">
          <el-icon><Lock /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">全校/院系全局禁排时段配置</h2>
          <p class="hero-desc">在此设置的时段将对全校所有专业班级、教师及教室生效（如周一早升旗校会、周三下午全院教研等）。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-select
          v-model="selectedSemesterId"
          placeholder="选择学期"
          style="width: 180px"
          @change="load"
        >
          <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button type="primary" :loading="saving" class="save-btn" @click="saveGrid">
          <el-icon><Check /></el-icon> 保存全校禁排
        </el-button>
        <el-button plain @click="resetAll">
          <el-icon><RefreshRight /></el-icon> 清空重置
        </el-button>
      </div>
    </div>

    <!-- 快捷预设规则开关栏 -->
    <div class="quick-presets-card">
      <div class="preset-title">
        <el-icon><Operation /></el-icon>
        <span>全校常规活动一键设置：</span>
      </div>
      <div class="preset-buttons">
        <el-button size="small" @click="applyGlobalPreset('wednesday-pm')">
          🏛️ 周三下午全校教研
        </el-button>
        <el-button size="small" @click="applyGlobalPreset('monday-am')">
          🚩 周一早晨升旗/院务会
        </el-button>
        <el-button size="small" @click="applyGlobalPreset('friday-pm')">
          🧹 周五下午大扫除/班会
        </el-button>
        <el-button size="small" @click="applyGlobalPreset('no-evening')">
          🌙 全周晚自习不排正课
        </el-button>
      </div>
    </div>

    <!-- 网格交互区域 -->
    <div class="grid-card">
      <div class="grid-toolbar-hint">
        <span class="hint-main">🖱️ 点击或滑动表格格子切换禁排状态（<strong class="text-danger">红色=全校硬禁排</strong>，点击表头可整行/整列批量应用）</span>
        <span class="blocked-count-tag">
          当前已禁排：<strong>{{ blockedHoursCount }}</strong> 节 / 周
        </span>
      </div>

      <div
        class="interactive-grid-wrap"
        @mouseleave="isMouseDown = false"
        @mouseup="isMouseDown = false"
      >
        <table class="blackout-matrix-table">
          <thead>
            <tr>
              <th class="matrix-corner">节次 / 时间</th>
              <th
                v-for="d in days"
                :key="d"
                class="matrix-day-th"
                @click="toggleColumn(d)"
                title="点击整列切换禁排"
              >
                <div class="col-header-inner">
                  <span class="day-text">{{ dayName(d) }}</span>
                  <span class="batch-hint">整天切换</span>
                </div>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in periodRows" :key="row.start">
              <td
                class="matrix-row-td"
                @click="toggleRow(row.start)"
                title="点击整行切换禁排"
              >
                <div class="row-header-inner">
                  <span class="r-label">{{ row.label }}</span>
                  <span class="r-time">{{ row.time }}</span>
                  <span class="batch-hint-row">整行切换</span>
                </div>
              </td>
              <td
                v-for="d in days"
                :key="d"
                :class="['matrix-cell', isBlocked(d, row.start) ? 'cell-blocked' : 'cell-free']"
                @mousedown.prevent="onCellMouseDown(d, row.start)"
                @mouseenter.prevent="onCellMouseEnter(d, row.start)"
              >
                <div class="cell-inner-wrap">
                  <div v-if="isBlocked(d, row.start)" class="blocked-badge">
                    🚫 全校禁排
                  </div>
                  <div v-else class="free-dot"></div>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Check, Lock, Operation, RefreshRight,
} from '@element-plus/icons-vue'
import {
  createGlobalBlackout, deleteGlobalBlackout, listGlobalBlackouts, listSemesters,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const semesters = ref([])
const selectedSemesterId = ref(0)
const rules = ref([])
const saving = ref(false)
const isMouseDown = ref(false)
const paintMode = ref(true) // true = add block, false = remove block

const days = [1, 2, 3, 4, 5]
const periodRows = [
  { label: '第1~2节', time: '08:00~09:35', start: 1, end: 2 },
  { label: '第3~4节', time: '10:00~11:35', start: 3, end: 4 },
  { label: '第5~6节', time: '14:00~15:35', start: 5, end: 6 },
  { label: '第7~8节', time: '16:00~17:35', start: 7, end: 8 },
  { label: '第9~10节', time: '19:00~20:35', start: 9, end: 10 },
]

const dayName = (d) => ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][d - 1]

const blockedMap = computed(() => {
  const map = {}
  for (const r of rules.value) {
    for (let p = r.period_start; p <= r.period_end; p++) {
      map[`${r.day_of_week}-${p}`] = r
    }
  }
  return map
})

const blockedHoursCount = computed(() => {
  let cnt = 0
  for (const d of days) {
    for (const r of periodRows) {
      if (isBlocked(d, r.start)) cnt += 2
    }
  }
  return cnt
})

function isBlocked(day, start) {
  return !!blockedMap.value[`${day}-${start}`]
}

function onCellMouseDown(day, start) {
  isMouseDown.value = true
  paintMode.value = !isBlocked(day, start)
  applyPaint(day, start, paintMode.value)
}

function onCellMouseEnter(day, start) {
  if (isMouseDown.value) {
    applyPaint(day, start, paintMode.value)
  }
}

function applyPaint(day, start, block) {
  const key = `${day}-${start}`
  const existing = blockedMap.value[key]
  if (!block && existing) {
    rules.value = rules.value.filter(r => r !== existing)
  } else if (block && !existing) {
    rules.value.push({
      id: -Date.now() - Math.random(),
      semester_id: selectedSemesterId.value,
      name: '全校时段禁排',
      day_of_week: day,
      period_start: start,
      period_end: Math.min(start + 1, 12),
      week_mode: 'ALL',
    })
  }
}

function toggleColumn(day) {
  const allBlocked = periodRows.every(r => isBlocked(day, r.start))
  for (const r of periodRows) {
    applyPaint(day, r.start, !allBlocked)
  }
}

function toggleRow(start) {
  const allBlocked = days.every(d => isBlocked(d, start))
  for (const d of days) {
    applyPaint(d, start, !allBlocked)
  }
}

function applyGlobalPreset(type) {
  if (type === 'wednesday-pm') {
    applyPaint(3, 5, true)
    applyPaint(3, 7, true)
    ElMessage.success('已应用「周三下午全校教研」')
  } else if (type === 'monday-am') {
    applyPaint(1, 1, true)
    ElMessage.success('已应用「周一早晨升旗/院务会」')
  } else if (type === 'friday-pm') {
    applyPaint(5, 7, true)
    ElMessage.success('已应用「周五下午班会大扫除」')
  } else if (type === 'no-evening') {
    for (const d of days) applyPaint(d, 9, true)
    ElMessage.success('已应用「全周晚自习不排正课」')
  }
}

function resetAll() {
  rules.value = []
  ElMessage.info('已清空所有全局禁排标记')
}

async function load() {
  if (!selectedSemesterId.value) return
  try {
    rules.value = await listGlobalBlackouts(selectedSemesterId.value)
  } catch (err) {
    console.error(err)
  }
}

async function saveGrid() {
  if (!selectedSemesterId.value) return ElMessage.warning('请先选择学期')
  const sid = selectedSemesterId.value
  saving.value = true
  try {
    const existing = await listGlobalBlackouts(sid)
    for (const r of existing) await deleteGlobalBlackout(r.id)
    for (const r of rules.value) {
      await createGlobalBlackout({
        semester_id: sid,
        name: r.name || '全校时段禁排',
        day_of_week: r.day_of_week,
        period_start: r.period_start,
        period_end: r.period_end,
        week_mode: 'ALL',
      })
    }
    ElMessage.success('全校禁排配置已成功保存！')
    await load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  semesters.value = await listSemesters()
  if (store.currentSemesterId) selectedSemesterId.value = store.currentSemesterId
  else if (semesters.value.length) selectedSemesterId.value = semesters.value[0].id
  await load()
})
</script>

<style scoped>
.blackouts-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.blackout-hero-header {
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
  background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
  box-shadow: 0 4px 10px rgba(239, 68, 68, 0.25);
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

.save-btn {
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
  font-weight: 600;
}

/* 快捷预设卡片 */
.quick-presets-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.preset-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary);
}

.preset-buttons {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

/* 网格卡片 */
.grid-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.grid-toolbar-hint {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #e2e8f0);
  margin-bottom: 14px;
}

.hint-main {
  font-size: 13px;
  color: var(--text-secondary);
}

.blocked-count-tag {
  font-size: 13px;
  color: var(--text-primary);
}

.blocked-count-tag strong {
  color: #ef4444;
  font-size: 15px;
}

.interactive-grid-wrap {
  overflow-x: auto;
  user-select: none;
}

.blackout-matrix-table {
  border-collapse: collapse;
  width: 100%;
  table-layout: fixed;
  background: var(--card-bg, #ffffff);
}

.blackout-matrix-table th,
.blackout-matrix-table td {
  border: 1px solid var(--border-color, #e2e8f0);
  height: 64px;
  text-align: center;
  vertical-align: middle;
  position: relative;
  transition: all 0.15s ease;
}

.matrix-corner {
  width: 130px;
  background: var(--bg-tertiary, #f8fafc);
  font-weight: 700;
  font-size: 12.5px;
  color: var(--text-secondary);
}

.matrix-day-th {
  background: var(--bg-tertiary, #f8fafc);
  height: 48px;
  cursor: pointer;
}

.matrix-day-th:hover {
  background: rgba(239, 68, 68, 0.1);
}

.col-header-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.day-text {
  font-weight: 700;
  font-size: 13px;
  color: var(--text-primary);
}

.batch-hint, .batch-hint-row {
  font-size: 10px;
  color: #ef4444;
  opacity: 0;
  transition: opacity 0.15s;
  font-weight: 600;
}

.matrix-day-th:hover .batch-hint,
.matrix-row-td:hover .batch-hint-row {
  opacity: 1;
}

.matrix-row-td {
  background: var(--bg-tertiary, #f8fafc);
  cursor: pointer;
  width: 130px;
}

.matrix-row-td:hover {
  background: rgba(239, 68, 68, 0.1);
}

.row-header-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.r-label {
  font-weight: 700;
  font-size: 13px;
  color: var(--text-primary);
}

.r-time {
  font-size: 11px;
  color: var(--text-secondary);
}

.matrix-cell {
  cursor: pointer;
  padding: 4px;
}

.matrix-cell:hover {
  outline: 2px solid #ef4444;
  z-index: 2;
}

.cell-free {
  background: var(--card-bg, #ffffff);
}

.cell-blocked {
  background: rgba(239, 68, 68, 0.18) !important;
  border-color: #f87171 !important;
}

.cell-inner-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.blocked-badge {
  font-size: 12px;
  font-weight: 800;
  color: #dc2626;
  background: rgba(254, 226, 226, 0.9);
  padding: 3px 8px;
  border-radius: 4px;
  box-shadow: 0 1px 2px rgba(220, 38, 38, 0.1);
}

.free-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--border-color, #e2e8f0);
}
</style>
