<template>
  <div class="preferences-container">
    <!-- 顶部核心信息与操作条 -->
    <div class="pref-hero-header">
      <div class="hero-left">
        <div class="hero-title-row">
          <div class="hero-icon-badge">
            <el-icon><Calendar /></el-icon>
          </div>
          <div>
            <h2 class="hero-title">教师排课意向与约束配置</h2>
            <p class="hero-desc">配置教师禁排时段、软性偏好及负荷上限。排课算法将严格遵守硬禁排，并优先满足软性倾向。</p>
          </div>
        </div>
      </div>

      <div class="hero-right">
        <div class="selector-group">
          <el-select
            v-model="selectedTeacherId"
            :disabled="store.user?.role === 'teacher'"
            placeholder="选择教师档案"
            class="teacher-select"
            @change="load"
          >
            <el-option
              v-for="t in teachers"
              :key="t.id"
              :label="`${t.name} · ${t.department || '教师'} (${t.title || '专任'})`"
              :value="t.id"
            />
          </el-select>

          <el-select
            v-model="selectedSemesterId"
            placeholder="选择学期"
            class="semester-select"
            @change="load"
          >
            <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </div>

        <div class="btn-group">
          <el-button type="primary" :loading="saving" class="save-btn" @click="save">
            <el-icon><Check /></el-icon> 保存偏好设置
          </el-button>
          <el-button plain @click="resetAll">
            <el-icon><RefreshRight /></el-icon> 一键清空
          </el-button>
        </div>
      </div>
    </div>

    <!-- 顶部状态指标面板 -->
    <el-row :gutter="14" class="metrics-grid">
      <el-col :xs="12" :sm="6">
        <div class="metric-card card-l1">
          <div class="metric-header">
            <span class="badge-dot dot-red"></span>
            <span class="m-title">硬性禁排 (L1)</span>
          </div>
          <div class="metric-value">
            <span class="num">{{ statCounts.l1 }}</span>
            <span class="unit">节 / 周</span>
          </div>
          <div class="m-sub">算法绝不安排该时段</div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-l2">
          <div class="metric-header">
            <span class="badge-dot dot-yellow"></span>
            <span class="m-title">软性不喜 (L2)</span>
          </div>
          <div class="metric-value">
            <span class="num">{{ statCounts.l2 }}</span>
            <span class="unit">节 / 周</span>
          </div>
          <div class="m-sub">产生扣分，优先避让</div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-l3">
          <div class="metric-header">
            <span class="badge-dot dot-green"></span>
            <span class="m-title">倾向优先 (L3)</span>
          </div>
          <div class="metric-value">
            <span class="num">{{ statCounts.l3 }}</span>
            <span class="unit">节 / 周</span>
          </div>
          <div class="m-sub">产生奖励，优先安排</div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-health">
          <div class="metric-header">
            <span class="m-title">可用槽位健康度</span>
            <span class="health-rate" :style="{ color: availabilityColor }">{{ availableRate }}%</span>
          </div>
          <el-progress
            :percentage="availableRate"
            :stroke-width="8"
            :show-text="false"
            :status="availableRate < 45 ? 'exception' : availableRate < 70 ? 'warning' : 'success'"
            class="health-bar"
          />
          <div class="m-sub" :style="{ color: availabilityColor }">
            {{ availableRate < 50 ? '⚠️ 约束偏紧，排课有冲突风险' : '✅ 约束合理，算法易收敛' }}
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 主体双栏区域 -->
    <el-row :gutter="16" class="main-layout-row">
      <!-- 左侧：常用快速规则与开关面板 -->
      <el-col :xs="24" :lg="8" class="left-panel-col">
        <div class="panel-box quick-rules-panel">
          <div class="panel-header">
            <div class="p-title">
              <el-icon><Operation /></el-icon>
              <span>常用排课规则快捷开关</span>
            </div>
            <el-tag size="small" type="primary" effect="plain">快速勾选</el-tag>
          </div>

          <div class="rules-list">
            <!-- 规则1: 不上早八 -->
            <div class="rule-item-card" :class="{ 'is-active': isRuleActive('no-morning-early') }">
              <div class="rule-info">
                <div class="rule-name">
                  <span>☕ 避开早八 (第1~2节不排)</span>
                </div>
                <div class="rule-desc">全周周一至周五 08:00~09:35 设为硬禁排</div>
              </div>
              <el-switch
                :model-value="isRuleActive('no-morning-early')"
                @change="toggleQuickRule('no-morning-early', $event)"
              />
            </div>

            <!-- 规则2: 不上晚上课 -->
            <div class="rule-item-card" :class="{ 'is-active': isRuleActive('no-evening') }">
              <div class="rule-info">
                <div class="rule-name">
                  <span>🌙 避开晚课 (晚上不授课)</span>
                </div>
                <div class="rule-desc">全周周一至周五 19:00 后设为硬禁排</div>
              </div>
              <el-switch
                :model-value="isRuleActive('no-evening')"
                @change="toggleQuickRule('no-evening', $event)"
              />
            </div>

            <!-- 规则3: 周三下午教研活动 -->
            <div class="rule-item-card" :class="{ 'is-active': isRuleActive('wednesday-pm') }">
              <div class="rule-info">
                <div class="rule-name">
                  <span>🏛️ 周三下午教研 / 会议</span>
                </div>
                <div class="rule-desc">每周三下午 5~8 节统一禁排</div>
              </div>
              <el-switch
                :model-value="isRuleActive('wednesday-pm')"
                @change="toggleQuickRule('wednesday-pm', $event)"
              />
            </div>

            <!-- 规则4: 不上下午课 -->
            <div class="rule-item-card" :class="{ 'is-active': isRuleActive('no-afternoon') }">
              <div class="rule-info">
                <div class="rule-name">
                  <span>☀️ 下午全不排 (专心科研/实验)</span>
                </div>
                <div class="rule-desc">周一至周五第 5~8 节全部设为硬禁排</div>
              </div>
              <el-switch
                :model-value="isRuleActive('no-afternoon')"
                @change="toggleQuickRule('no-afternoon', $event)"
              />
            </div>

            <!-- 规则5: 不上上午课 -->
            <div class="rule-item-card" :class="{ 'is-active': isRuleActive('no-morning') }">
              <div class="rule-info">
                <div class="rule-name">
                  <span>🌤️ 上午全不排 (上午有固定事务)</span>
                </div>
                <div class="rule-desc">周一至周五第 1~4 节全部设为硬禁排</div>
              </div>
              <el-switch
                :model-value="isRuleActive('no-morning')"
                @change="toggleQuickRule('no-morning', $event)"
              />
            </div>
          </div>

          <!-- 指定免排整天 (Free Days) -->
          <div class="section-divider">
            <span>📅 指定免排日 (整天无教学)</span>
          </div>
          <div class="day-checkbox-group">
            <el-checkbox-group v-model="selectedFreeDays" @change="onFreeDaysChange">
              <el-checkbox-button v-for="d in days" :key="d" :value="d">
                {{ dayName(d) }}
              </el-checkbox-button>
            </el-checkbox-group>
          </div>

          <!-- 负荷上限控制 -->
          <div class="section-divider">
            <span>⚖️ 教学负荷与偏好模式</span>
          </div>
          <div class="load-control-box">
            <div class="load-row">
              <span class="load-label">单日最大授课节数：</span>
              <el-input-number v-model="dailyLimit" :min="0" :max="12" size="default" />
            </div>
            <p class="load-hint">0 表示不限上限；通常建议 4~6 节（超额算法将重度扣分）。</p>
          </div>
        </div>
      </el-col>

      <!-- 右侧：精细网格交互与画笔工作区 -->
      <el-col :xs="24" :lg="16" class="right-panel-col">
        <div class="panel-box grid-panel">
          <!-- 画笔工具栏 -->
          <div class="paint-header-toolbar">
            <div class="brush-selector-box">
              <span class="brush-tool-title"><el-icon><EditPen /></el-icon> 画笔涂抹工具：</span>
              <el-radio-group v-model="activeBrush" size="default" class="brush-radio-group">
                <el-radio-button value="L1">
                  <span class="brush-tag tag-l1">🔴 硬禁排 (绝不可排)</span>
                </el-radio-button>
                <el-radio-button value="L2">
                  <span class="brush-tag tag-l2">🟡 软不喜 (尽量不排)</span>
                </el-radio-button>
                <el-radio-button value="L3">
                  <span class="brush-tag tag-l3">🟢 倾向 (优先排)</span>
                </el-radio-button>
                <el-radio-button value="CLEAR">
                  <span class="brush-tag tag-clear">⚪ 橡皮擦 (清除)</span>
                </el-radio-button>
              </el-radio-group>
            </div>

            <div class="grid-actions-hint">
              <span class="hint-text">🖱️ 按住鼠标滑动可批量涂抹，右键单击清除</span>
            </div>
          </div>

          <!-- 时段交互表格 -->
          <div
            class="interactive-grid-wrap"
            @mouseleave="isMouseDown = false"
            @mouseup="isMouseDown = false"
          >
            <table class="pref-matrix-table">
              <thead>
                <tr>
                  <th class="matrix-corner">节次 / 时间</th>
                  <th
                    v-for="d in days"
                    :key="d"
                    class="matrix-day-th"
                    @click="applyToColumn(d)"
                    title="点击整列应用当前画笔"
                  >
                    <div class="col-header-inner">
                      <span class="day-text">{{ dayName(d) }}</span>
                      <span class="batch-hint">整天应用</span>
                    </div>
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in periodRows" :key="row.start">
                  <td
                    class="matrix-row-td"
                    @click="applyToRow(row.start)"
                    title="点击整行应用当前画笔"
                  >
                    <div class="row-header-inner">
                      <span class="r-label">{{ row.label }}</span>
                      <span class="r-time">{{ row.time }}</span>
                      <span class="batch-hint-row">整行应用</span>
                    </div>
                  </td>
                  <td
                    v-for="d in days"
                    :key="d"
                    :class="['matrix-cell', cellClass(d, row.start)]"
                    @mousedown.prevent="onCellMouseDown(d, row.start)"
                    @mouseenter.prevent="onCellMouseEnter(d, row.start)"
                    @contextmenu.prevent="clearCell(d, row.start)"
                  >
                    <div class="cell-inner-wrap">
                      <div v-if="cells[`${d}-${row.start}`]" class="cell-status-pill">
                        {{ cellBadgeText(d, row.start) }}
                      </div>
                      <div v-else class="cell-empty-dot"></div>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 底部图例 -->
          <div class="matrix-legend-footer">
            <div class="legend-items">
              <span class="legend-badge"><i class="sq sq-l1"></i> 硬禁排 (L1 绝不排)</span>
              <span class="legend-badge"><i class="sq sq-l2"></i> 软不喜 (L2 尽量不排)</span>
              <span class="legend-badge"><i class="sq sq-l3"></i> 倾向优先 (L3 奖励分)</span>
              <span class="legend-badge"><i class="sq sq-empty"></i> 无特殊限制</span>
            </div>
            <div class="quick-clear-link" @click="resetAll">
              <el-icon><Delete /></el-icon> 清空当前教师全部标记
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Calendar, Check, Delete, EditPen, Operation, RefreshRight,
} from '@element-plus/icons-vue'
import {
  batchCreatePreferences, deletePreference, listPreferences, listSemesters, listTeachers,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const teachers = ref([])
const semesters = ref([])
const selectedTeacherId = ref(0)
const selectedSemesterId = ref(0)
const cells = reactive({})   // key: `${day}-${start}` -> L1/L2/L3
const dailyLimit = ref(0)
const saving = ref(false)

const activeBrush = ref('L1')
const isMouseDown = ref(false)
const selectedFreeDays = ref([])

const days = [1, 2, 3, 4, 5]
const periodRows = [
  { label: '第1~2节', time: '08:00~09:35', start: 1, end: 2 },
  { label: '第3~4节', time: '10:00~11:35', start: 3, end: 4 },
  { label: '第5~6节', time: '14:00~15:35', start: 5, end: 6 },
  { label: '第7~8节', time: '16:00~17:35', start: 7, end: 8 },
  { label: '第9~10节', time: '19:00~20:35', start: 9, end: 10 },
]

const dayName = (d) => ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][d - 1]

// 统计指标
const statCounts = computed(() => {
  let l1 = 0, l2 = 0, l3 = 0
  for (const v of Object.values(cells)) {
    if (v === 'L1') l1 += 2
    else if (v === 'L2') l2 += 2
    else if (v === 'L3') l3 += 2
  }
  return { l1, l2, l3 }
})

const totalSlotHours = days.length * periodRows.length * 2 // 50节
const availableRate = computed(() => {
  const blocked = statCounts.value.l1
  const rate = Math.round(((totalSlotHours - blocked) / totalSlotHours) * 100)
  return Math.max(0, Math.min(100, rate))
})

const availabilityColor = computed(() => {
  if (availableRate.value < 50) return '#ef4444'
  if (availableRate.value < 75) return '#f59e0b'
  return '#10b981'
})

function cellClass(day, start) {
  const v = cells[`${day}-${start}`]
  return v ? v.toLowerCase() : 'empty'
}

function cellBadgeText(day, start) {
  const v = cells[`${day}-${start}`]
  if (v === 'L1') return '硬禁排'
  if (v === 'L2') return '软不喜'
  if (v === 'L3') return '倾向优先'
  return ''
}

// ---------- 常用快捷规则检测与切换 ----------
function isRuleActive(ruleType) {
  if (ruleType === 'no-morning-early') {
    return days.every(d => cells[`${d}-1`] === 'L1')
  }
  if (ruleType === 'no-evening') {
    return days.every(d => cells[`${d}-9`] === 'L1')
  }
  if (ruleType === 'wednesday-pm') {
    return cells['3-5'] === 'L1' && cells['3-7'] === 'L1'
  }
  if (ruleType === 'no-afternoon') {
    return days.every(d => cells[`${d}-5`] === 'L1' && cells[`${d}-7`] === 'L1')
  }
  if (ruleType === 'no-morning') {
    return days.every(d => cells[`${d}-1`] === 'L1' && cells[`${d}-3`] === 'L1')
  }
  return false
}

function toggleQuickRule(ruleType, enable) {
  if (ruleType === 'no-morning-early') {
    for (const d of days) {
      if (enable) cells[`${d}-1`] = 'L1'
      else if (cells[`${d}-1`] === 'L1') delete cells[`${d}-1`]
    }
  } else if (ruleType === 'no-evening') {
    for (const d of days) {
      if (enable) cells[`${d}-9`] = 'L1'
      else if (cells[`${d}-9`] === 'L1') delete cells[`${d}-9`]
    }
  } else if (ruleType === 'wednesday-pm') {
    if (enable) {
      cells['3-5'] = 'L1'
      cells['3-7'] = 'L1'
    } else {
      if (cells['3-5'] === 'L1') delete cells['3-5']
      if (cells['3-7'] === 'L1') delete cells['3-7']
    }
  } else if (ruleType === 'no-afternoon') {
    for (const d of days) {
      if (enable) {
        cells[`${d}-5`] = 'L1'
        cells[`${d}-7`] = 'L1'
      } else {
        if (cells[`${d}-5`] === 'L1') delete cells[`${d}-5`]
        if (cells[`${d}-7`] === 'L1') delete cells[`${d}-7`]
      }
    }
  } else if (ruleType === 'no-morning') {
    for (const d of days) {
      if (enable) {
        cells[`${d}-1`] = 'L1'
        cells[`${d}-3`] = 'L1'
      } else {
        if (cells[`${d}-1`] === 'L1') delete cells[`${d}-1`]
        if (cells[`${d}-3`] === 'L1') delete cells[`${d}-3`]
      }
    }
  }
}

function onFreeDaysChange(newFreeDays) {
  for (const d of days) {
    const isFree = newFreeDays.includes(d)
    for (const r of periodRows) {
      const key = `${d}-${r.start}`
      if (isFree) {
        cells[key] = 'L1'
      } else if (cells[key] === 'L1') {
        delete cells[key]
      }
    }
  }
}

function updateFreeDaysFromCells() {
  const free = []
  for (const d of days) {
    const isWholeDayBlocked = periodRows.every(r => cells[`${d}-${r.start}`] === 'L1')
    if (isWholeDayBlocked) free.push(d)
  }
  selectedFreeDays.value = free
}

// ---------- 画笔与涂抹逻辑 ----------
function applyBrush(day, start) {
  const key = `${day}-${start}`
  if (activeBrush.value === 'CLEAR') {
    delete cells[key]
  } else {
    cells[key] = activeBrush.value
  }
  updateFreeDaysFromCells()
}

function onCellMouseDown(day, start) {
  isMouseDown.value = true
  applyBrush(day, start)
}

function onCellMouseEnter(day, start) {
  if (isMouseDown.value) {
    applyBrush(day, start)
  }
}

function clearCell(day, start) {
  delete cells[`${day}-${start}`]
  updateFreeDaysFromCells()
}

// ---------- 整行 / 整列批量应用 ----------
function applyToColumn(day) {
  const b = activeBrush.value
  for (const row of periodRows) {
    const key = `${day}-${row.start}`
    if (b === 'CLEAR') delete cells[key]
    else cells[key] = b
  }
  updateFreeDaysFromCells()
  ElMessage.success(`已为【${dayName(day)}】批量应用画笔`)
}

function applyToRow(start) {
  const b = activeBrush.value
  for (const d of days) {
    const key = `${d}-${start}`
    if (b === 'CLEAR') delete cells[key]
    else cells[key] = b
  }
  updateFreeDaysFromCells()
  ElMessage.success('已为该节次所有天批量应用画笔')
}

function resetAll() {
  Object.keys(cells).forEach(k => delete cells[k])
  dailyLimit.value = 0
  selectedFreeDays.value = []
  ElMessage.info('已清空全部排课偏好')
}

async function load() {
  if (!selectedTeacherId.value || !selectedSemesterId.value) return
  Object.keys(cells).forEach(k => delete cells[k])
  dailyLimit.value = 0
  try {
    const prefs = await listPreferences(selectedTeacherId.value, selectedSemesterId.value)
    for (const p of prefs) {
      if (p.level === 'L4') {
        dailyLimit.value = p.daily_limit || 0
        continue
      }
      const start = p.period_start || 1
      if (p.day_of_week) {
        cells[`${p.day_of_week}-${start}`] = p.level
      } else {
        for (const d of days) cells[`${d}-${start}`] = p.level
      }
    }
    updateFreeDaysFromCells()
  } catch (err) {
    console.error(err)
  }
}

async function save() {
  if (!selectedTeacherId.value) return ElMessage.warning('请选择教师')
  const sid = selectedSemesterId.value
  saving.value = true
  try {
    const prefs = await listPreferences(selectedTeacherId.value, sid)
    for (const p of prefs) await deletePreference(p.id)
    const batch = []
    for (const [key, level] of Object.entries(cells)) {
      const [day, start] = key.split('-').map(Number)
      batch.push({
        teacher_id: selectedTeacherId.value,
        semester_id: sid,
        level,
        day_of_week: day,
        period_start: start,
        period_end: Math.min(start + 1, 12),
        week_mode: 'ALL',
      })
    }
    if (dailyLimit.value > 0) {
      batch.push({
        teacher_id: selectedTeacherId.value,
        semester_id: sid,
        level: 'L4',
        daily_limit: dailyLimit.value,
      })
    }
    if (batch.length) await batchCreatePreferences(batch)
    ElMessage.success('教师排课偏好已成功保存！')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  teachers.value = await listTeachers()
  semesters.value = await listSemesters()
  if (store.user?.role === 'teacher' && store.user?.teacher_id) {
    selectedTeacherId.value = store.user.teacher_id
  } else if (teachers.value.length) {
    selectedTeacherId.value = teachers.value[0].id
  }
  if (store.currentSemesterId) selectedSemesterId.value = store.currentSemesterId
  else if (semesters.value.length) selectedSemesterId.value = semesters.value[0].id
  await load()
})
</script>

<style scoped>
.preferences-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 顶部 Hero Header */
.pref-hero-header {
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
}

.hero-title-row {
  display: flex;
  align-items: center;
  gap: 14px;
}

.hero-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
  box-shadow: 0 4px 10px rgba(37, 99, 235, 0.25);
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
  gap: 12px;
  flex-wrap: wrap;
}

.selector-group {
  display: flex;
  gap: 10px;
}

.teacher-select {
  width: 240px;
}

.semester-select {
  width: 160px;
}

.btn-group {
  display: flex;
  gap: 8px;
}

.save-btn {
  font-weight: 600;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
}

/* 统计卡片指标 */
.metrics-grid {
  margin-bottom: 2px;
}

.metric-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.metric-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 8px -1px rgba(0, 0, 0, 0.06);
}

.metric-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.badge-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot-red { background: #ef4444; box-shadow: 0 0 6px #ef4444; }
.dot-yellow { background: #f59e0b; box-shadow: 0 0 6px #f59e0b; }
.dot-green { background: #10b981; box-shadow: 0 0 6px #10b981; }

.m-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary, #64748b);
}

.metric-value {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.metric-value .num {
  font-size: 24px;
  font-weight: 800;
  color: var(--text-primary, #0f172a);
  letter-spacing: -0.02em;
}

.metric-value .unit {
  font-size: 12px;
  color: var(--text-secondary, #64748b);
}

.m-sub {
  font-size: 11.5px;
  color: var(--text-secondary, #64748b);
}

.health-rate {
  font-size: 16px;
  font-weight: 800;
  margin-left: auto;
}

.health-bar {
  margin: 4px 0 2px;
}

/* 主体栏目卡片 */
.panel-box {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  height: 100%;
  box-sizing: border-box;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #e2e8f0);
  margin-bottom: 14px;
}

.p-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
}

/* 快捷规则列表 */
.rules-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.rule-item-card {
  border: 1px solid var(--border-color, #e2e8f0);
  background: var(--bg-tertiary, #f8fafc);
  border-radius: 8px;
  padding: 12px 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  transition: all 0.2s ease;
}

.rule-item-card.is-active {
  border-color: #fca5a5;
  background: rgba(239, 68, 68, 0.08);
}

.rule-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.rule-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-primary, #0f172a);
}

.rule-desc {
  font-size: 11.5px;
  color: var(--text-secondary, #64748b);
}

.section-divider {
  margin: 16px 0 10px;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text-secondary, #475569);
  display: flex;
  align-items: center;
  gap: 6px;
}

.day-checkbox-group {
  margin-bottom: 14px;
}

.day-checkbox-group :deep(.el-checkbox-button__inner) {
  padding: 8px 12px;
  font-size: 12px;
}

.load-control-box {
  background: var(--bg-tertiary, #f8fafc);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 8px;
  padding: 12px 14px;
}

.load-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.load-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.load-hint {
  margin: 6px 0 0;
  font-size: 11px;
  color: var(--text-secondary);
}

/* 右侧网格工作区 */
.paint-header-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-color, #e2e8f0);
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}

.brush-selector-box {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.brush-tool-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 4px;
}

.brush-tag {
  font-weight: 700;
  font-size: 12px;
}

.tag-l1 { color: #dc2626; }
.tag-l2 { color: #d97706; }
.tag-l3 { color: #059669; }

.grid-actions-hint .hint-text {
  font-size: 11.5px;
  color: var(--text-secondary);
}

.interactive-grid-wrap {
  overflow-x: auto;
  user-select: none;
}

.pref-matrix-table {
  border-collapse: collapse;
  width: 100%;
  table-layout: fixed;
  background: var(--card-bg, #ffffff);
}

.pref-matrix-table th,
.pref-matrix-table td {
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
  background: rgba(59, 130, 246, 0.12);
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
  color: #2563eb;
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
  background: rgba(59, 130, 246, 0.12);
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
  outline: 2px solid #3b82f6;
  z-index: 2;
}

.matrix-cell.empty {
  background: var(--card-bg, #ffffff);
}

.matrix-cell.l1 {
  background: rgba(239, 68, 68, 0.22) !important;
  border-color: #f87171 !important;
}

.matrix-cell.l2 {
  background: rgba(245, 158, 11, 0.22) !important;
  border-color: #fbbf24 !important;
}

.matrix-cell.l3 {
  background: rgba(16, 185, 129, 0.22) !important;
  border-color: #34d399 !important;
}

.cell-inner-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.cell-status-pill {
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.02em;
  padding: 3px 8px;
  border-radius: 4px;
}

.matrix-cell.l1 .cell-status-pill {
  color: #dc2626;
  background: rgba(254, 226, 226, 0.8);
}

.matrix-cell.l2 .cell-status-pill {
  color: #b45309;
  background: rgba(254, 243, 199, 0.8);
}

.matrix-cell.l3 .cell-status-pill {
  color: #047857;
  background: rgba(209, 250, 229, 0.8);
}

.cell-empty-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--border-color, #e2e8f0);
}

.matrix-legend-footer {
  margin-top: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color, #e2e8f0);
}

.legend-items {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}

.legend-badge {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.sq {
  width: 12px;
  height: 12px;
  border-radius: 3px;
  display: inline-block;
}

.sq-l1 { background: rgba(239, 68, 68, 0.4); border: 1px solid #ef4444; }
.sq-l2 { background: rgba(245, 158, 11, 0.4); border: 1px solid #f59e0b; }
.sq-l3 { background: rgba(16, 185, 129, 0.4); border: 1px solid #10b981; }
.sq-empty { background: var(--card-bg, #ffffff); border: 1px solid var(--border-color, #cbd5e1); }

.quick-clear-link {
  font-size: 12px;
  color: #ef4444;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  font-weight: 600;
  transition: opacity 0.15s;
}

.quick-clear-link:hover {
  opacity: 0.8;
  text-decoration: underline;
}

@media (max-width: 992px) {
  .left-panel-col {
    margin-bottom: 16px;
  }
}
</style>
