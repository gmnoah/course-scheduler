<template>
  <el-card class="timetable-card">
    <div class="toolbar">
      <el-radio-group v-model="viewType" size="default" class="view-type-radios">
        <el-radio-button value="class">班级课表</el-radio-button>
        <el-radio-button value="teacher">教师课表</el-radio-button>
        <el-radio-button value="room">教室课表</el-radio-button>
        <el-radio-button value="course">课程课表</el-radio-button>
      </el-radio-group>

      <el-select v-model="entityId" placeholder="选择查看对象" filterable style="width: 220px">
        <el-option v-for="e in entities" :key="e.id" :label="e.name" :value="e.id" />
      </el-select>

      <el-select v-model="semesterId" placeholder="学期" style="width: 160px" @change="onSemesterChange">
        <el-option v-for="s in semesters" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>

      <!-- 动态教学周选择器 -->
      <el-select v-model="selectedWeek" placeholder="周次" style="width: 140px">
        <el-option :value="0" label="全学期总览" />
        <el-option v-for="w in totalWeeks" :key="w" :value="w" :label="`第 ${w} 周 (${w % 2 === 1 ? '单' : '双'}周)`" />
      </el-select>

      <div class="action-buttons">
        <el-button type="success" plain size="small" @click="exportExcel">
          <el-icon><Download /></el-icon> 导出Excel
        </el-button>
        <el-button type="primary" plain size="small" @click="exportIcs">
          <el-icon><Calendar /></el-icon> 导出日历(.ics)
        </el-button>
        <el-button size="small" @click="printTimetable">
          <el-icon><Printer /></el-icon> 打印
        </el-button>
      </div>
    </div>

    <!-- 移动端星期切换栏 -->
    <div v-if="isMobile" class="mobile-day-tabs">
      <el-segmented
        v-model="mobileDay"
        :options="mobileDayOptions"
        block
      />
    </div>

    <!-- 拖拽微调提示条 -->
    <div v-if="dragState.active" class="drag-hint-bar">
      <el-alert
        type="warning"
        :closable="false"
        show-icon
        :title="`正在调整课程「${dragState.item?.course_name}」：将卡片拖入目标绿色槽位完成调整，拖至已有课程格子可选择对调。`"
      />
    </div>

    <el-alert
      v-if="!items.length"
      type="info"
      show-icon
      :closable="false"
      title="当前暂无课表数据。请先在「自动排课」中生成方案，或在「方案管理」中发布方案。"
      style="margin-top: 12px"
    />

    <!-- 移动端单日卡片日程视图 -->
    <div v-else-if="isMobile" class="mobile-day-schedule">
      <div class="mobile-schedule-header">
        <strong>{{ currentEntityName }}</strong> · {{ dayName(mobileDay) }} 课程安排
      </div>
      <div
        v-for="row in periodRows"
        :key="row.start"
        class="mobile-period-card"
      >
        <div class="mobile-period-label">
          <span class="p-num">{{ row.label }}</span>
          <span class="p-time">{{ row.time }}</span>
        </div>
        <div class="mobile-period-body">
          <template v-if="filteredCells(mobileDay, row.start).length">
            <div
              v-for="cell in filteredCells(mobileDay, row.start)"
              :key="cell.id"
              class="course-block mobile-course-block"
              :style="{ background: colorFor(cell.course_id) }"
              @click="openDetail(cell)"
            >
              <div class="course-header">
                <span class="course-name">{{ cell.course_name }}</span>
                <el-tag size="small" type="info">{{ weeksText(cell.weeks) }}</el-tag>
              </div>
              <div class="course-meta">
                <el-icon><User /></el-icon> {{ cell.teacher_names.join('、') || '暂无教师' }}
              </div>
              <div class="course-meta">
                <el-icon><Location /></el-icon> {{ cell.classroom_name || '未分配教室' }}
              </div>
              <div v-if="viewType !== 'class'" class="course-meta">
                <el-icon><School /></el-icon> {{ cell.class_names.join('、') }}
              </div>
            </div>
          </template>
          <div v-else class="mobile-empty-slot">
            无课程安排
          </div>
        </div>
      </div>
    </div>

    <!-- 桌面端与平板完整网格视图 -->
    <div v-else class="timetable-wrap" id="printable-timetable">
      <div class="timetable-header-info">
        <h3 class="tt-title">{{ currentEntityName }} · {{ semesterName }} 课程表</h3>
        <span class="tt-subtitle">{{ selectedWeek === 0 ? '全学期课表视图' : `第 ${selectedWeek} 周课表` }}</span>
      </div>

      <table class="tt-grid">
        <thead>
          <tr>
            <th class="corner">节次 / 时间</th>
            <th v-for="d in days" :key="d" class="day-th">
              <div class="day-title">{{ dayName(d) }}</div>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in periodRows" :key="row.start">
            <td class="row-label">
              <div class="period-name">{{ row.label }}</div>
              <div class="period-time">{{ row.time }}</div>
            </td>
            <td
              v-for="d in days"
              :key="d"
              class="tt-cell"
              :class="cellHighlightClass(d, row.start)"
              @dragover.prevent="onDragOver(d, row.start)"
              @dragleave="onDragLeave(d, row.start)"
              @drop="onDrop(d, row.start)"
            >
              <div
                v-for="cell in filteredCells(d, row.start)"
                :key="cell.id"
                class="course-block"
                :class="{ 'is-dragging': dragState.item?.id === cell.id }"
                :style="{ background: colorFor(cell.course_id) }"
                draggable="true"
                @dragstart="onDragStart($event, cell)"
                @dragend="onDragEnd"
                @click="openDetail(cell)"
              >
                <div class="course-header">
                  <span class="course-name">{{ cell.course_name }}</span>
                  <span class="drag-handle" title="按住拖拽调整">⠿</span>
                </div>
                <div class="course-meta teacher-meta">
                  <el-icon><User /></el-icon> {{ cell.teacher_names.join('、') || '暂无教师' }}
                </div>
                <div class="course-meta room-meta">
                  <el-icon><Location /></el-icon> {{ cell.classroom_name || '未分配教室' }}
                </div>
                <div v-if="viewType !== 'class'" class="course-meta class-meta">
                  <el-icon><School /></el-icon> {{ cell.class_names.join('、') }}
                </div>
                <div v-if="cell.weeks.length" class="course-meta weeks-tag">
                  {{ weeksText(cell.weeks) }}
                </div>
              </div>

              <!-- 空白槽位拖拽接收提示 -->
              <div
                v-if="dragState.active && isSlotValid(d, row.start)"
                class="drop-target-hint"
              >
                可放置在此
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 课程详情与微调抽屉 -->
    <el-drawer v-model="drawerVisible" title="课程排课详情与微调" :size="isMobile ? '100%' : '420px'">
      <template v-if="activeItem">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="课程名称">
            <strong>{{ activeItem.course_name }}</strong>
            <span v-if="activeItem.course_no" style="color: #6b7280; margin-left: 6px">({{ activeItem.course_no }})</span>
          </el-descriptions-item>
          <el-descriptions-item label="任课教师">
            {{ activeItem.teacher_names.join('、') || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="授课班级">
            {{ activeItem.class_names.join('、') || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="当前时段">
            {{ dayName(activeItem.day_of_week) }} 第{{ activeItem.period_start }}~{{ activeItem.period_end }}节 (连排{{ activeItem.period_end - activeItem.period_start + 1 }}节)
          </el-descriptions-item>
          <el-descriptions-item label="上课教室">
            {{ activeItem.classroom_name || '待定' }}
            <span v-if="activeItem.classroom_capacity"> (容量 {{ activeItem.classroom_capacity }} 人)</span>
          </el-descriptions-item>
          <el-descriptions-item label="排课周次">
            {{ weeksText(activeItem.weeks) }} (共 {{ activeItem.weeks.length }} 周)
          </el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">微调与调整</el-divider>
        <el-form :model="adjustForm" label-width="80px" style="margin-top: 14px">
          <el-form-item label="调整星期">
            <el-select v-model="adjustForm.day_of_week" style="width: 100%">
              <el-option v-for="d in days" :key="d" :label="dayName(d)" :value="d" />
            </el-select>
          </el-form-item>
          <el-form-item label="调整节次">
            <el-select v-model="adjustForm.period_start" style="width: 100%">
              <el-option v-for="r in periodRows" :key="r.start" :label="`${r.label} (${r.time})`" :value="r.start" />
            </el-select>
          </el-form-item>
          <el-form-item label="分配教室">
            <el-select v-model="adjustForm.classroom_id" placeholder="选择教室" style="width: 100%">
              <el-option v-for="r in rooms" :key="r.id" :label="`${r.name} (${r.capacity}人/${r.room_type})`" :value="r.id" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="adjusting" @click="submitManualAdjust">保存调整</el-button>
            <el-button @click="drawerVisible = false">取消</el-button>
          </el-form-item>
        </el-form>
      </template>
    </el-drawer>

    <!-- 交换对调确认弹窗 -->
    <el-dialog v-model="swapDialog.visible" title="课程时段对调" width="460px">
      <p>目标槽位已存在课程<strong>「{{ swapDialog.targetItem?.course_name }}」</strong>。</p>
      <p>是否将<strong>「{{ swapDialog.sourceItem?.course_name }}」</strong>与<strong>「{{ swapDialog.targetItem?.course_name }}」</strong>进行时段对调？</p>
      <template #footer>
        <el-button @click="swapDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="swapping" @click="confirmSwap">确认对调</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Calendar, Download, Location, Printer, School, User } from '@element-plus/icons-vue'
import * as XLSX from 'xlsx'
import {
  adjustScheduleItem,
  getCurrentTimetable,
  getValidSlots,
  listClasses,
  listClassrooms,
  listCourses,
  listSemesters,
  listTeachers,
  swapScheduleItems,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const viewType = ref('class')
const entityId = ref(0)
const semesterId = ref(0)
const selectedWeek = ref(0)
const semesters = ref([])
const classes = ref([])
const teachers = ref([])
const rooms = ref([])
const courses = ref([])
const items = ref([])
const planId = ref(null)

const isMobile = ref(window.innerWidth < 768)
const mobileDay = ref(Math.min(5, Math.max(1, new Date().getDay() || 1)))
const mobileDayOptions = [
  { label: '周一', value: 1 },
  { label: '周二', value: 2 },
  { label: '周三', value: 3 },
  { label: '周四', value: 4 },
  { label: '周五', value: 5 },
]

const drawerVisible = ref(false)
const activeItem = ref(null)
const adjusting = ref(false)
const swapping = ref(false)

const adjustForm = reactive({
  day_of_week: 1,
  period_start: 1,
  classroom_id: null,
})

const swapDialog = reactive({
  visible: false,
  sourceItem: null,
  targetItem: null,
})

// 拖拽状态
const dragState = reactive({
  active: false,
  item: null,
  validSlots: [],
  hoverDay: null,
  hoverPeriod: null,
})

const days = [1, 2, 3, 4, 5]
const periodRows = [
  { label: '第1~2节', time: '08:00 - 09:35', start: 1, end: 2 },
  { label: '第3~4节', time: '10:00 - 11:35', start: 3, end: 4 },
  { label: '第5~6节', time: '14:00 - 15:35', start: 5, end: 6 },
  { label: '第7~8节', time: '16:00 - 17:35', start: 7, end: 8 },
  { label: '第9~10节', time: '19:00 - 20:35', start: 9, end: 10 },
]

const dayName = (d) => ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][d - 1]

const currentSemester = computed(() => semesters.value.find(s => s.id === semesterId.value))
const totalWeeks = computed(() => currentSemester.value?.total_weeks || 18)
const semesterName = computed(() => currentSemester.value?.name || '当前学期')

const entities = computed(() => {
  if (viewType.value === 'class') return classes.value.map(c => ({ id: c.id, name: `${c.name} (${c.student_count || 0}人)` }))
  if (viewType.value === 'teacher') return teachers.value.map(t => ({ id: t.id, name: `${t.name} (${t.title || t.department || '教师'})` }))
  if (viewType.value === 'room') return rooms.value.map(r => ({ id: r.id, name: `${r.name} (${r.capacity}座)` }))
  return courses.value.map(c => ({ id: c.id, name: c.name }))
})

const currentEntityName = computed(() => {
  const found = entities.value.find(e => e.id === entityId.value)
  return found ? found.name : '全部'
})

const colors = [
  '#e0f2fe', '#dcfce7', '#fef9c3', '#fae8ff', '#ede9fe',
  '#ffedd5', '#ccfbf1', '#fce7f3', '#fef3c7', '#e2e8f0',
]

function colorFor(courseId) {
  return colors[courseId % colors.length]
}

function filteredCells(day, start) {
  return items.value.filter(i => {
    if (i.day_of_week !== day || i.period_start !== start) return false
    if (selectedWeek.value > 0) {
      return (i.weeks || []).includes(selectedWeek.value)
    }
    return true
  })
}

function weeksText(weeks) {
  if (!weeks || !weeks.length) return ''
  const sorted = [...weeks].sort((a, b) => a - b)
  if (sorted.length === 1) return `第${sorted[0]}周`
  const allOdd = sorted.every(w => w % 2 === 1)
  const allEven = sorted.every(w => w % 2 === 0)
  if (allOdd) return `单周 第${sorted[0]}~${sorted[sorted.length - 1]}周`
  if (allEven) return `双周 第${sorted[0]}~${sorted[sorted.length - 1]}周`
  if (sorted[sorted.length - 1] - sorted[0] + 1 === sorted.length) {
    return `第${sorted[0]}~${sorted[sorted.length - 1]}周`
  }
  return `第${sorted.join(',')}周`
}

async function load() {
  const planData = await getCurrentTimetable(semesterId.value || undefined)
  planId.value = planData.plan_id
  const all = planData.items || []
  if (!entityId.value) {
    items.value = all
    return
  }
  if (viewType.value === 'class') {
    items.value = all.filter(i => (i.class_ids || []).includes(entityId.value))
  } else if (viewType.value === 'teacher') {
    items.value = all.filter(i => (i.teacher_ids || []).includes(entityId.value))
  } else if (viewType.value === 'room') {
    items.value = all.filter(i => i.classroom_id === entityId.value)
  } else {
    items.value = all.filter(i => i.course_id === entityId.value)
  }
}

async function onSemesterChange() {
  courses.value = await listCourses(semesterId.value || undefined)
  await load()
}

watch([viewType, entityId], () => {
  if (!entities.value.length) {
    entityId.value = 0
    items.value = []
    return
  }
  if (!entities.value.find(e => e.id === entityId.value)) {
    entityId.value = entities.value[0]?.id || 0
  }
  load()
})

function handleResize() {
  isMobile.value = window.innerWidth < 768
}

// ---------- 拖拽微调与高亮 ----------
async function onDragStart(event, item) {
  dragState.active = true
  dragState.item = item
  event.dataTransfer.effectAllowed = 'move'
  try {
    const res = await getValidSlots({
      plan_id: planId.value,
      item_id: item.id,
      course_id: item.course_id,
    })
    dragState.validSlots = res.slots || []
  } catch (e) {
    console.error(e)
  }
}

function onDragEnd() {
  dragState.active = false
  dragState.item = null
  dragState.validSlots = []
  dragState.hoverDay = null
  dragState.hoverPeriod = null
}

function isSlotValid(day, start) {
  if (!dragState.validSlots.length) return true
  const slot = dragState.validSlots.find(s => s.day_of_week === day && s.period_start === start)
  return slot ? slot.valid : true
}

function cellHighlightClass(day, start) {
  if (!dragState.active) return ''
  const isHover = dragState.hoverDay === day && dragState.hoverPeriod === start
  const valid = isSlotValid(day, start)
  return {
    'slot-valid': valid,
    'slot-invalid': !valid,
    'slot-hover': isHover,
  }
}

function onDragOver(day, start) {
  dragState.hoverDay = day
  dragState.hoverPeriod = start
}

function onDragLeave(day, start) {
  if (dragState.hoverDay === day && dragState.hoverPeriod === start) {
    dragState.hoverDay = null
    dragState.hoverPeriod = null
  }
}

async function onDrop(day, start) {
  const source = dragState.item
  if (!source) return
  if (source.day_of_week === day && source.period_start === start) {
    onDragEnd()
    return
  }

  const existing = items.value.find(i => i.day_of_week === day && i.period_start === start && i.id !== source.id)
  if (existing) {
    swapDialog.sourceItem = source
    swapDialog.targetItem = existing
    swapDialog.visible = true
    onDragEnd()
    return
  }

  try {
    const res = await adjustScheduleItem({
      item_id: source.id,
      day_of_week: day,
      period_start: start,
      classroom_id: source.classroom_id,
    })
    if (res.ok) {
      ElMessage.success(res.message || '调整成功')
    } else {
      ElMessage.warning(res.message || '调整成功但存在冲突')
    }
    await load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '调整失败')
  } finally {
    onDragEnd()
  }
}

async function confirmSwap() {
  swapping.value = true
  try {
    const res = await swapScheduleItems({
      plan_id: planId.value,
      item_a_id: swapDialog.sourceItem.id,
      item_b_id: swapDialog.targetItem.id,
    })
    if (res.ok) {
      ElMessage.success('对调成功')
    } else {
      ElMessage.warning(res.message || '对调产生冲突')
    }
    swapDialog.visible = false
    await load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '对调失败')
  } finally {
    swapping.value = false
  }
}

// ---------- 详情抽屉与表单调整 ----------
function openDetail(cell) {
  activeItem.value = cell
  adjustForm.day_of_week = cell.day_of_week
  adjustForm.period_start = cell.period_start
  adjustForm.classroom_id = cell.classroom_id
  drawerVisible.value = true
}

async function submitManualAdjust() {
  adjusting.value = true
  try {
    const res = await adjustScheduleItem({
      item_id: activeItem.value.id,
      day_of_week: adjustForm.day_of_week,
      period_start: adjustForm.period_start,
      classroom_id: adjustForm.classroom_id,
    })
    if (res.ok) {
      ElMessage.success('微调已保存')
    } else {
      ElMessage.warning(res.message || '保存成功但存在冲突')
    }
    drawerVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '保存失败')
  } finally {
    adjusting.value = false
  }
}

// ---------- 导出 Excel / 日历 / 打印 ----------
function exportExcel() {
  const data = []
  for (const i of items.value) {
    data.push({
      星期: dayName(i.day_of_week),
      节次: `第${i.period_start}~${i.period_end}节`,
      课程名称: i.course_name,
      课程号: i.course_no || '',
      任课教师: (i.teacher_names || []).join('、'),
      上课班级: (i.class_names || []).join('、'),
      上课教室: i.classroom_name || '待定',
      周次安排: weeksText(i.weeks),
    })
  }
  const ws = XLSX.utils.json_to_sheet(data)
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '课表')
  const fileName = `课表_${semesterName.value}_${viewType.value}_${currentEntityName.value}.xlsx`
  XLSX.writeFile(wb, fileName)
  ElMessage.success('已导出 Excel 文件')
}

function exportIcs() {
  if (!planId.value) {
    ElMessage.warning('当前无有效排课方案')
    return
  }
  let url = `/api/timetable/export/ics?plan_id=${planId.value}`
  if (viewType.value === 'class' && entityId.value) url += `&class_id=${entityId.value}`
  if (viewType.value === 'teacher' && entityId.value) url += `&teacher_id=${entityId.value}`
  if (viewType.value === 'room' && entityId.value) url += `&classroom_id=${entityId.value}`

  const a = document.createElement('a')
  a.href = url
  a.download = `timetable-${currentEntityName.value}.ics`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  ElMessage.success('正在下载日历订阅文件 (.ics)，可直接导入手机日历')
}

function printTimetable() {
  window.print()
}

onMounted(async () => {
  window.addEventListener('resize', handleResize)
  semesters.value = await listSemesters()
  semesterId.value = store.currentSemesterId || semesters.value[0]?.id || 0
  classes.value = await listClasses()
  teachers.value = await listTeachers()
  rooms.value = await listClassrooms()
  courses.value = await listCourses(semesterId.value || undefined)
  if (store.user?.role === 'teacher' && store.user?.teacher_id) {
    viewType.value = 'teacher'
    entityId.value = store.user.teacher_id
  } else if (entities.value.length) {
    entityId.value = entities.value[0].id
  }
  await load()
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.timetable-card {
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
}

.toolbar {
  display: flex;
  gap: 10px;
  margin-bottom: 14px;
  flex-wrap: wrap;
  align-items: center;
}

.action-buttons {
  margin-left: auto;
  display: flex;
  gap: 6px;
}

.mobile-day-tabs {
  margin-bottom: 14px;
}

.mobile-day-schedule {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mobile-schedule-header {
  padding: 8px 12px;
  background: var(--bg-tertiary, #f1f5f9);
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-primary);
}

.mobile-period-card {
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 8px;
  padding: 10px 12px;
  background: var(--card-bg, #ffffff);
}

.mobile-period-label {
  display: flex;
  justify-content: space-between;
  border-bottom: 1px dashed var(--border-color, #e2e8f0);
  padding-bottom: 6px;
  margin-bottom: 8px;
}

.p-num {
  font-weight: 700;
  font-size: 13px;
  color: var(--text-primary);
}

.p-time {
  font-size: 11px;
  color: var(--text-secondary);
}

.mobile-course-block {
  margin-bottom: 8px;
}

.mobile-empty-slot {
  font-size: 12px;
  color: var(--text-secondary);
  text-align: center;
  padding: 8px 0;
}

.drag-hint-bar {
  margin-bottom: 14px;
}

.timetable-header-info {
  margin-bottom: 12px;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.tt-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
}

.tt-subtitle {
  font-size: 12px;
  color: var(--text-secondary);
}

.timetable-wrap {
  overflow-x: auto;
}

.tt-grid {
  border-collapse: collapse;
  width: 100%;
  table-layout: fixed;
  background: var(--card-bg, #ffffff);
}

.tt-grid th,
.tt-grid td {
  border: 1px solid var(--border-color, #e2e8f0);
  min-width: 150px;
  height: 90px;
  vertical-align: top;
  padding: 6px;
  position: relative;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.tt-grid th {
  background: var(--bg-tertiary, #f8fafc);
  font-weight: 600;
  color: var(--text-primary);
  text-align: center;
  height: 42px;
}

.corner {
  width: 120px;
  min-width: 120px;
}

.row-label {
  background: var(--bg-tertiary, #f8fafc);
  text-align: center;
  vertical-align: middle !important;
  width: 120px;
}

.period-name {
  font-weight: 700;
  color: var(--text-primary);
  font-size: 13px;
}

.period-time {
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.course-block {
  border-radius: 8px;
  padding: 7px 9px;
  margin-bottom: 6px;
  font-size: 12px;
  cursor: grab;
  border: 1px solid rgba(0, 0, 0, 0.06);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  user-select: none;
}

.course-block:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.course-block.is-dragging {
  opacity: 0.4;
  border: 2px dashed #3b82f6;
}

.course-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.course-name {
  font-weight: 700;
  color: #0f172a !important;
  font-size: 13px;
  line-height: 1.3;
}

.drag-handle {
  color: #64748b;
  font-size: 14px;
  cursor: grab;
}

.course-meta {
  color: #334155;
  font-size: 11.5px;
  margin-top: 2px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.weeks-tag {
  color: #1d4ed8;
  font-weight: 600;
  margin-top: 4px;
  background: rgba(255, 255, 255, 0.7);
  padding: 1px 4px;
  border-radius: 4px;
  display: inline-flex;
}

/* 拖拽高亮槽位样式 */
.tt-cell.slot-valid {
  background-color: rgba(34, 197, 94, 0.15) !important;
  border: 1.5px dashed #22c55e !important;
}

.tt-cell.slot-invalid {
  background-color: rgba(239, 68, 68, 0.15) !important;
  border: 1px solid #ef4444 !important;
}

.tt-cell.slot-hover {
  background-color: rgba(34, 197, 94, 0.3) !important;
  border: 2px solid #16a34a !important;
}

.drop-target-hint {
  font-size: 11px;
  color: #16a34a;
  font-weight: 600;
  text-align: center;
  margin-top: 16px;
}

/* 打印专用样式 */
@media print {
  body * {
    visibility: hidden;
  }
  #printable-timetable,
  #printable-timetable * {
    visibility: visible;
  }
  #printable-timetable {
    position: absolute;
    left: 0;
    top: 0;
    width: 100%;
  }
  .toolbar,
  .action-buttons,
  .drag-handle,
  .el-drawer {
    display: none !important;
  }
}
</style>
