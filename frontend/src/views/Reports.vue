<template>
  <div class="reports-container">
    <!-- 头部 Hero Header -->
    <div class="reports-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge">
          <el-icon><TrendCharts /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">教务排课综合统计与分析报表</h2>
          <p class="hero-desc">全景展示课程落实率、教师课时工作量负荷分布及教学场地资源利用率。</p>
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
        <el-button type="success" class="export-btn" @click="exportExcel">
          <el-icon><Download /></el-icon> 导出全量 Excel 报表
        </el-button>
      </div>
    </div>

    <template v-if="stats">
      <!-- 3 大总览指标卡 -->
      <el-row :gutter="16" class="stats-overview-row">
        <el-col :xs="24" :sm="8">
          <div class="stat-overview-card">
            <span class="o-label">开设课程总数</span>
            <div class="o-val-box">
              <span class="o-val text-primary">{{ stats.course_count }}</span>
              <span class="o-unit">门课程</span>
            </div>
            <span class="o-sub">本学期开设教学班及课程总规模</span>
          </div>
        </el-col>

        <el-col :xs="24" :sm="8">
          <div class="stat-overview-card">
            <span class="o-label">当前生效排课方案</span>
            <div class="o-val-box">
              <span class="o-val-text">{{ stats.plan ? stats.plan.name : '暂无生效方案' }}</span>
            </div>
            <span class="o-sub">
              {{ stats.plan?.is_published ? '✓ 已正式对全校发布' : '草稿微调中' }}
            </span>
          </div>
        </el-col>

        <el-col :xs="24" :sm="8">
          <div class="stat-overview-card">
            <span class="o-label">学时排课总缺口</span>
            <div class="o-val-box">
              <span class="o-val" :class="gapTotal === 0 ? 'text-emerald' : 'text-danger'">
                {{ gapTotal }}
              </span>
              <span class="o-unit">节课时</span>
            </div>
            <span class="o-sub">
              {{ gapTotal === 0 ? '✓ 全量课时 100% 成功排入' : '⚠️ 尚有未排满课程' }}
            </span>
          </div>
        </el-col>
      </el-row>

      <!-- 选项卡详情报表 -->
      <div class="panel-card">
        <el-tabs v-model="activeTab" class="report-tabs">
          <!-- 1. 课程落实率与学时缺口 -->
          <el-tab-pane label="📚 课程落实与学时统计" name="courses">
            <el-table :data="stats.course_stats" border stripe class="report-table">
              <el-table-column prop="course_name" label="课程名称" min-width="180">
                <template #default="{ row }">
                  <strong>{{ row.course_name }}</strong>
                </template>
              </el-table-column>
              <el-table-column prop="plan_hours" label="计划学时" width="110" align="center">
                <template #default="{ row }">{{ row.plan_hours }} 节</template>
              </el-table-column>
              <el-table-column prop="scheduled_hours" label="已排学时" width="110" align="center">
                <template #default="{ row }">{{ row.scheduled_hours }} 节</template>
              </el-table-column>
              <el-table-column label="缺口状态" width="120" align="center">
                <template #default="{ row }">
                  <el-tag v-if="row.gap > 0" type="danger" size="small">缺 {{ row.gap }} 节</el-tag>
                  <el-tag v-else type="success" size="small" effect="plain">已排满</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="落实进度" min-width="180">
                <template #default="{ row }">
                  <el-progress
                    :percentage="row.plan_hours ? Math.min(100, Math.round((row.scheduled_hours / row.plan_hours) * 100)) : 0"
                    :status="row.gap > 0 ? 'exception' : 'success'"
                    :stroke-width="8"
                  />
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- 2. 教室场地利用率 -->
          <el-tab-pane label="🏫 教室场地利用率" name="rooms">
            <el-table :data="stats.room_stats" border stripe class="report-table">
              <el-table-column prop="classroom_name" label="教室名称" min-width="160">
                <template #default="{ row }">
                  <strong>{{ row.classroom_name }}</strong>
                </template>
              </el-table-column>
              <el-table-column prop="room_type" label="教室类型" width="130" align="center">
                <template #default="{ row }">
                  <el-tag size="small">{{ row.room_type || '普通教室' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="capacity" label="容纳座位" width="110" align="center">
                <template #default="{ row }">{{ row.capacity }} 座</template>
              </el-table-column>
              <el-table-column prop="occupied_slots" label="周排课节数" width="120" align="center">
                <template #default="{ row }">
                  <span class="font-bold text-primary">{{ row.occupied_slots }} 节</span>
                </template>
              </el-table-column>
              <el-table-column label="场地使用负荷" min-width="180">
                <template #default="{ row }">
                  <!-- 假设每周标准槽位为 50 节 -->
                  <el-progress
                    :percentage="Math.min(100, Math.round(((row.occupied_slots || 0) / 40) * 100))"
                    :stroke-width="8"
                    color="#2563eb"
                  />
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- 3. 教师工作量负荷 -->
          <el-tab-pane label="👨‍🏫 教师授课负荷分布" name="teachers">
            <el-table :data="stats.teacher_stats" border stripe class="report-table">
              <el-table-column prop="teacher_name" label="教师姓名" min-width="160">
                <template #default="{ row }">
                  <strong>{{ row.teacher_name }}</strong>
                </template>
              </el-table-column>
              <el-table-column prop="total_hours" label="总授课学时" width="140" align="center">
                <template #default="{ row }">
                  <span class="font-bold text-emerald">{{ row.total_hours }} 节</span>
                </template>
              </el-table-column>
              <el-table-column label="工作量水平" min-width="200">
                <template #default="{ row }">
                  <el-progress
                    :percentage="Math.min(100, Math.round(((row.total_hours || 0) / 20) * 100))"
                    :status="row.total_hours > 18 ? 'warning' : 'success'"
                    :stroke-width="8"
                  />
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, TrendCharts } from '@element-plus/icons-vue'
import * as XLSX from 'xlsx'
import { getStats, listSemesters } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const semesters = ref([])
const semesterId = ref(0)
const stats = ref(null)
const activeTab = ref('courses')

const gapTotal = computed(() =>
  (stats.value?.course_stats || []).reduce((s, c) => s + c.gap, 0))

async function load() {
  stats.value = await getStats(semesterId.value || undefined)
}

function exportExcel() {
  if (!stats.value) return
  const ws1 = XLSX.utils.json_to_sheet(stats.value.course_stats || [])
  const ws2 = XLSX.utils.json_to_sheet(stats.value.room_stats || [])
  const ws3 = XLSX.utils.json_to_sheet(stats.value.teacher_stats || [])
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws1, '课程学时统计')
  XLSX.utils.book_append_sheet(wb, ws2, '教室利用率')
  XLSX.utils.book_append_sheet(wb, ws3, '教师工作量')
  XLSX.writeFile(wb, '高校智能排课综合统计报表.xlsx')
  ElMessage.success('统计报表已成功导出为 Excel 文件！')
}

onMounted(async () => {
  semesters.value = await listSemesters()
  semesterId.value = store.currentSemesterId || semesters.value[0]?.id || 0
  await load()
})
</script>

<style scoped>
.reports-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.reports-hero-header {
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
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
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
  gap: 10px;
}

.export-btn {
  font-weight: 600;
}

/* 概览卡片 */
.stats-overview-row {
  margin-bottom: 2px;
}

.stat-overview-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.o-label {
  font-size: 12.5px;
  color: var(--text-secondary, #64748b);
  font-weight: 600;
}

.o-val-box {
  display: flex;
  align-items: baseline;
  gap: 6px;
  margin: 2px 0;
}

.o-val {
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.o-val-text {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-primary);
}

.o-unit {
  font-size: 12px;
  color: var(--text-secondary);
}

.o-sub {
  font-size: 11.5px;
  color: var(--text-secondary, #64748b);
}

.text-primary { color: #2563eb; }
.text-emerald { color: #10b981; }
.text-danger { color: #ef4444; }

.panel-card {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.report-tabs :deep(.el-tabs__item) {
  font-weight: 600;
  font-size: 14px;
}
</style>
