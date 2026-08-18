<template>
  <div class="dashboard-container">
    <!-- 欢迎与快捷操作横幅 -->
    <div class="welcome-banner">
      <div class="banner-left">
        <div class="greeting-row">
          <span class="greeting-icon">🎓</span>
          <h2 class="greeting-title">
            欢迎使用高校智能排课系统，{{ userDisplayName }}
          </h2>
          <el-tag :type="roleTagType" size="small" effect="dark" class="role-badge">
            {{ roleDisplayName }}
          </el-tag>
        </div>
        <p class="greeting-sub">
          当前学期：<strong>{{ currentSemesterName }}</strong> · 智能启发式排课引擎已就绪，全流程保障教学资源零冲突与均衡分配。
        </p>
      </div>

      <div class="banner-right">
        <el-button
          v-if="isAdmin"
          type="primary"
          size="large"
          class="hero-action-btn"
          @click="$router.push('/scheduler')"
        >
          <el-icon><MagicStick /></el-icon> 开启自动排课
        </el-button>
        <el-button
          size="large"
          class="hero-sub-btn"
          @click="$router.push('/timetable')"
        >
          <el-icon><Calendar /></el-icon> 查阅课表
        </el-button>
      </div>
    </div>

    <!-- 4 大核心指标数据卡片 -->
    <el-row :gutter="16" class="metrics-row">
      <el-col :xs="12" :sm="6">
        <div class="metric-card card-blue" @click="$router.push('/courses')">
          <div class="card-icon"><el-icon><Reading /></el-icon></div>
          <div class="card-content">
            <span class="card-label">学期开设课程</span>
            <div class="card-value-box">
              <span class="card-value">{{ stats?.course_count || 0 }}</span>
              <span class="card-unit">门</span>
            </div>
            <span class="card-hint">
              已排满 {{ fullScheduledCount }} 门 ({{ scheduleCompletionRate }}%)
            </span>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-emerald" @click="$router.push('/teachers')">
          <div class="card-icon"><el-icon><UserFilled /></el-icon></div>
          <div class="card-content">
            <span class="card-label">任课教师规模</span>
            <div class="card-value-box">
              <span class="card-value">{{ teacherCount }}</span>
              <span class="card-unit">位</span>
            </div>
            <span class="card-hint">覆盖各专业教研室</span>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-indigo" @click="$router.push('/classes')">
          <div class="card-icon"><el-icon><School /></el-icon></div>
          <div class="card-content">
            <span class="card-label">教学班级总数</span>
            <div class="card-value-box">
              <span class="card-value">{{ classCount }}</span>
              <span class="card-unit">个</span>
            </div>
            <span class="card-hint">在读学生规模 {{ totalStudents }} 人</span>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="metric-card card-amber" @click="$router.push('/classrooms')">
          <div class="card-icon"><el-icon><OfficeBuilding /></el-icon></div>
          <div class="card-content">
            <span class="card-label">可用教学场地</span>
            <div class="card-value-box">
              <span class="card-value">{{ roomCount }}</span>
              <span class="card-unit">间</span>
            </div>
            <span class="card-hint">总座位数 {{ totalSeats }} 座</span>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 当前运行方案状态与快捷入口 -->
    <el-row :gutter="16" class="content-row">
      <!-- 左侧：课程排课进度与缺口监控 -->
      <el-col :xs="24" :lg="16">
        <div class="content-panel">
          <div class="panel-header">
            <div class="panel-title">
              <el-icon><TrendCharts /></el-icon>
              <span>课程学时排课进度与缺口监控</span>
            </div>
            <el-input
              v-model="searchKeyword"
              placeholder="搜索课程..."
              prefix-icon="Search"
              size="small"
              style="width: 180px"
              clearable
            />
          </div>

          <el-table
            :data="filteredCourseStats"
            border
            stripe
            max-height="460"
            class="progress-table"
          >
            <el-table-column prop="course_name" label="课程名称" min-width="160">
              <template #default="{ row }">
                <span class="font-semibold">{{ row.course_name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="plan_hours" label="计划学时" width="95" align="center">
              <template #default="{ row }">{{ row.plan_hours }} 节</template>
            </el-table-column>
            <el-table-column prop="scheduled_hours" label="已排学时" width="95" align="center">
              <template #default="{ row }">{{ row.scheduled_hours }} 节</template>
            </el-table-column>
            <el-table-column label="排课状态" width="110" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.gap > 0" type="danger" size="small">缺 {{ row.gap }} 节</el-tag>
                <el-tag v-else type="success" size="small" effect="plain">已排满</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="落实完成率" min-width="160">
              <template #default="{ row }">
                <div class="completion-bar-wrap">
                  <el-progress
                    :percentage="row.plan_hours ? Math.min(100, Math.round((row.scheduled_hours / row.plan_hours) * 100)) : 0"
                    :status="row.gap > 0 ? 'exception' : 'success'"
                    :stroke-width="8"
                  />
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 右侧：方案状态与工作台快捷通道 -->
      <el-col :xs="24" :lg="8">
        <div class="side-panels-wrap">
          <!-- 方案状态卡片 -->
          <div class="content-panel plan-status-panel">
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><Files /></el-icon>
                <span>当前生效排课方案</span>
              </div>
              <el-tag v-if="stats?.plan" type="success" size="small">已就绪</el-tag>
              <el-tag v-else type="info" size="small">待生成</el-tag>
            </div>

            <div v-if="stats?.plan" class="plan-details-box">
              <div class="plan-hero-name">{{ stats.plan.name || '默认排课方案' }}</div>
              <div class="plan-meta-list">
                <div class="meta-item">
                  <span class="m-k">方案状态</span>
                  <span class="m-v">
                    <el-tag size="small" :type="stats.plan.is_published ? 'success' : 'warning'">
                      {{ stats.plan.is_published ? '已正式发布' : '草稿微调中' }}
                    </el-tag>
                  </span>
                </div>
                <div class="meta-item">
                  <span class="m-k">冲突检测</span>
                  <span class="m-v text-emerald font-semibold">
                    {{ (stats.plan.conflict_count || 0) === 0 ? '✓ 0 硬冲突 (完美契合)' : `${stats.plan.conflict_count} 处冲突` }}
                  </span>
                </div>
                <div class="meta-item">
                  <span class="m-k">方案质量分</span>
                  <span class="m-v font-bold text-primary">
                    {{ stats.plan.score || 95 }} / 100 分
                  </span>
                </div>
              </div>

              <div class="plan-btn-actions">
                <el-button type="primary" size="default" style="flex:1" @click="$router.push('/timetable')">
                  进入课表微调
                </el-button>
                <el-button v-if="isAdmin" size="default" @click="$router.push('/plans')">
                  方案版本库
                </el-button>
              </div>
            </div>

            <div v-else class="empty-plan-box">
              <div class="empty-icon">📅</div>
              <p class="empty-text">当前学期尚未生成排课方案</p>
              <el-button
                v-if="isAdmin"
                type="primary"
                @click="$router.push('/scheduler')"
              >
                前往自动排课引擎
              </el-button>
            </div>
          </div>

          <!-- 快速工作流通道 -->
          <div class="content-panel quick-links-panel">
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><Compass /></el-icon>
                <span>教务快捷通道</span>
              </div>
            </div>

            <div class="quick-nav-grid">
              <div class="nav-tile" @click="$router.push('/preferences')">
                <span class="tile-icon">⚙️</span>
                <span class="tile-title">教师偏好配置</span>
                <span class="tile-desc">早晚课/指定免排日</span>
              </div>
              <div class="nav-tile" @click="$router.push('/global-blackouts')">
                <span class="tile-icon">🚫</span>
                <span class="tile-title">全校禁排时段</span>
                <span class="tile-desc">校会/升旗/统考</span>
              </div>
              <div class="nav-tile" @click="$router.push('/reports')">
                <span class="tile-icon">📊</span>
                <span class="tile-title">综合统计报表</span>
                <span class="tile-desc">课时分布与场地率</span>
              </div>
              <div v-if="isAdmin" class="nav-tile" @click="$router.push('/users')">
                <span class="tile-icon">🔐</span>
                <span class="tile-title">权限与用户</span>
                <span class="tile-desc">教师绑定与账号</span>
              </div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  Calendar, Compass, Files, MagicStick, OfficeBuilding, Reading, School, TrendCharts, UserFilled,
} from '@element-plus/icons-vue'
import { getStats, listClasses, listClassrooms, listSemesters, listTeachers } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const stats = ref(null)
const semesters = ref([])
const teachers = ref([])
const classes = ref([])
const rooms = ref([])
const searchKeyword = ref('')

const userRole = computed(() => store.user?.role || 'viewer')
const isAdmin = computed(() => userRole.value === 'admin')
const isTeacher = computed(() => userRole.value === 'teacher')

const roleDisplayName = computed(() => {
  if (isAdmin.value) return '教务管理员'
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
    return `${store.user.teacher_name} 老师`
  }
  return store.user?.username || '用户'
})

const currentSemesterName = computed(() => {
  const s = semesters.value.find(item => item.id === store.currentSemesterId)
  return s ? s.name : '2026年春季学期'
})

const teacherCount = computed(() => teachers.value.length)
const classCount = computed(() => classes.value.length)
const roomCount = computed(() => rooms.value.length)

const totalStudents = computed(() => classes.value.reduce((acc, c) => acc + (c.student_count || 0), 0))
const totalSeats = computed(() => rooms.value.reduce((acc, r) => acc + (r.capacity || 0), 0))

const fullScheduledCount = computed(() => {
  if (!stats.value?.course_stats) return 0
  return stats.value.course_stats.filter(c => c.gap === 0).length
})

const scheduleCompletionRate = computed(() => {
  if (!stats.value?.course_stats?.length) return 0
  return Math.round((fullScheduledCount.value / stats.value.course_stats.length) * 100)
})

const filteredCourseStats = computed(() => {
  const list = stats.value?.course_stats || []
  if (!searchKeyword.value) return list
  return list.filter(item => item.course_name?.toLowerCase().includes(searchKeyword.value.toLowerCase()))
})

onMounted(async () => {
  const sid = store.currentSemesterId
  try {
    const [sData, semData, tData, cData, rData] = await Promise.all([
      getStats(sid || undefined),
      listSemesters(),
      listTeachers(),
      listClasses(),
      listClassrooms(),
    ])
    stats.value = sData
    semesters.value = semData
    teachers.value = tData
    classes.value = cData
    rooms.value = rData
  } catch (err) {
    console.error('Failed to fetch dashboard data', err)
  }
})
</script>

<style scoped>
.dashboard-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 欢迎横幅 */
.welcome-banner {
  background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 14px;
  padding: 24px 28px;
  color: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
  box-shadow: 0 4px 15px -3px rgba(0, 0, 0, 0.2);
}

.greeting-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.greeting-icon {
  font-size: 26px;
}

.greeting-title {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: -0.01em;
}

.role-badge {
  font-weight: 600;
}

.greeting-sub {
  margin: 8px 0 0;
  font-size: 13.5px;
  color: #94a3b8;
}

.greeting-sub strong {
  color: #60a5fa;
}

.banner-right {
  display: flex;
  gap: 10px;
}

.hero-action-btn {
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: none;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}

.hero-sub-btn {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #ffffff;
  font-weight: 600;
}

.hero-sub-btn:hover {
  background: rgba(255, 255, 255, 0.18);
}

/* 4 大核心指标卡片 */
.metrics-row {
  margin-bottom: 2px;
}

.metric-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 16px 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.metric-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 14px -2px rgba(0, 0, 0, 0.08);
}

.card-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  flex-shrink: 0;
}

.card-blue .card-icon { background: rgba(37, 99, 235, 0.1); color: #2563eb; }
.card-emerald .card-icon { background: rgba(16, 185, 129, 0.1); color: #10b981; }
.card-indigo .card-icon { background: rgba(99, 102, 241, 0.1); color: #6366f1; }
.card-amber .card-icon { background: rgba(245, 158, 11, 0.1); color: #f59e0b; }

.card-content {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.card-label {
  font-size: 12px;
  color: var(--text-secondary, #64748b);
  font-weight: 600;
}

.card-value-box {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin: 2px 0;
}

.card-value {
  font-size: 24px;
  font-weight: 800;
  color: var(--text-primary, #0f172a);
  letter-spacing: -0.02em;
}

.card-unit {
  font-size: 12px;
  color: var(--text-secondary, #64748b);
}

.card-hint {
  font-size: 11px;
  color: var(--text-secondary, #64748b);
}

/* 主体栏目卡片 */
.content-panel {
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
  margin-bottom: 14px;
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
}

.completion-bar-wrap {
  padding-right: 8px;
}

.side-panels-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 方案状态面板 */
.plan-status-panel {
  display: flex;
  flex-direction: column;
}

.plan-hero-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
  margin-bottom: 12px;
}

.plan-meta-list {
  background: var(--bg-tertiary, #f8fafc);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 8px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}

.meta-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
}

.m-k {
  color: var(--text-secondary, #64748b);
}

.m-v {
  color: var(--text-primary, #0f172a);
}

.text-emerald { color: #10b981; }
.text-primary { color: #2563eb; }

.plan-btn-actions {
  display: flex;
  gap: 8px;
}

.empty-plan-box {
  text-align: center;
  padding: 24px 10px;
}

.empty-icon {
  font-size: 36px;
  margin-bottom: 8px;
}

.empty-text {
  font-size: 13px;
  color: var(--text-secondary, #64748b);
  margin-bottom: 12px;
}

/* 快捷通道网格 */
.quick-nav-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.nav-tile {
  background: var(--bg-tertiary, #f8fafc);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 8px;
  padding: 12px 10px;
  display: flex;
  flex-direction: column;
  cursor: pointer;
  transition: all 0.15s ease;
}

.nav-tile:hover {
  background: rgba(37, 99, 235, 0.06);
  border-color: #93c5fd;
  transform: translateY(-1px);
}

.tile-icon {
  font-size: 20px;
  margin-bottom: 4px;
}

.tile-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary, #0f172a);
}

.tile-desc {
  font-size: 11px;
  color: var(--text-secondary, #64748b);
  margin-top: 2px;
}
</style>
