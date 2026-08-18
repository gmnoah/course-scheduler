<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-course">
          <el-icon><Reading /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">学期教学执行计划与课程管理</h2>
          <p class="hero-desc">配置学期开设课程、授课教师、上课班级、周学时、连排节数及场地特殊要求。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增课程
        </el-button>
        <el-button @click="importRef.click()">
          <el-icon><Upload /></el-icon> Excel 导入
        </el-button>
        <el-button plain @click="downloadTemplate">
          <el-icon><Download /></el-icon> 下载导入模板
        </el-button>
        <input ref="importRef" type="file" accept=".xlsx,.xls" style="display:none" @change="onImport" />
      </div>
    </div>

    <div class="panel-card">
      <div class="table-toolbar">
        <div class="toolbar-left">
          <span class="table-summary">共 <strong>{{ filtered.length }}</strong> 门开设课程</span>
        </div>
        <div class="toolbar-right">
          <el-input
            v-model="keyword"
            placeholder="搜索课程名称 / 课程号 / 教师..."
            prefix-icon="Search"
            clearable
            style="width: 260px"
          />
        </div>
      </div>

      <el-table :data="filtered" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="65" align="center" />
        <el-table-column prop="course_no" label="课程号" width="110" align="center">
          <template #default="{ row }">
            <span class="font-mono text-secondary">{{ row.course_no || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="课程名称" min-width="160">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="credit" label="学分" width="75" align="center" />
        <el-table-column prop="total_hours" label="总学时" width="85" align="center">
          <template #default="{ row }">{{ row.total_hours }} 节</template>
        </el-table-column>
        <el-table-column prop="weekly_hours" label="周学时" width="85" align="center">
          <template #default="{ row }">{{ row.weekly_hours }} 节/周</template>
        </el-table-column>
        <el-table-column label="连排模式" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" type="info">{{ row.block_len }} 节连排</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="开课周次" width="120" align="center">
          <template #default="{ row }">
            <span class="text-xs">{{ weekModeText(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="上课班级" min-width="150">
          <template #default="{ row }">
            <el-tag
              v-for="c in row.class_ids"
              :key="c"
              size="small"
              style="margin-right: 4px; margin-bottom: 2px"
            >
              {{ className(c) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="任课教师" min-width="130">
          <template #default="{ row }">
            <span class="font-medium">{{ row.teacher_names?.join('、') || '未分配' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="教室要求" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ roomTypeMap[row.room_type_req] || '不限' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑课程执行计划' : '新增课程执行计划'" width="640px">
      <el-form :model="form" label-width="95px" style="margin-top: 10px">
        <el-row :gutter="14">
          <el-col :span="12">
            <el-form-item label="课程代码">
              <el-input v-model="form.course_no" placeholder="如 CS101" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="课程名称" required>
              <el-input v-model="form.name" placeholder="如 数据结构与算法" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="14">
          <el-col :span="8">
            <el-form-item label="学分">
              <el-input-number v-model="form.credit" :min="0" :step="0.5" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="总学时" required>
              <el-input-number v-model="form.total_hours" :min="1" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="周学时" required>
              <el-input-number v-model="form.weekly_hours" :min="1" style="width:100%" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="14">
          <el-col :span="12">
            <el-form-item label="连排模式">
              <el-select v-model="form.block_len" style="width:100%">
                <el-option v-for="n in [1, 2, 3, 4]" :key="n" :label="`${n} 节连排 (每次上课 ${n * 45} 分钟)`" :value="n" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="教室要求">
              <el-select v-model="form.room_type_req" placeholder="不限" style="width:100%" clearable>
                <el-option v-for="(label, key) in roomTypeMap" :key="key" :label="label" :value="key" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="周次模式">
          <el-radio-group v-model="form.week_mode" @change="onWeekModeChange">
            <el-radio value="ALL">全学期 (1~16周)</el-radio>
            <el-radio value="RANGE">指定区间</el-radio>
            <el-radio value="ODD">单周</el-radio>
            <el-radio value="EVEN">双周</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item v-if="form.week_mode !== 'ALL'" label="周次范围">
          <div style="display:flex; gap:10px; align-items:center">
            <span>第</span>
            <el-input-number v-model="form.week_start" :min="1" :max="30" />
            <span>周 至 第</span>
            <el-input-number v-model="form.week_end" :min="1" :max="30" />
            <span>周</span>
          </div>
        </el-form-item>

        <el-form-item label="上课班级" required>
          <el-select v-model="form.class_ids" multiple placeholder="请选择上课班级（支持合班）" style="width:100%">
            <el-option v-for="c in classes" :key="c.id" :label="`${c.name} (${c.student_count || 0}人)`" :value="c.id" />
          </el-select>
        </el-form-item>

        <el-form-item label="任课教师" required>
          <el-select v-model="form.teacher_ids" multiple placeholder="请选择主讲教师" style="width:100%">
            <el-option v-for="t in teachers" :key="t.id" :label="`${t.name} (${t.department || '教师'})`" :value="t.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存课程</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Download, Plus, Reading, Upload,
} from '@element-plus/icons-vue'
import {
  createCourse, deleteCourse, importExcel, listClasses, listCourses, listTeachers, updateCourse,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const rows = ref([])
const classes = ref([])
const teachers = ref([])
const keyword = ref('')
const dialogVisible = ref(false)
const form = reactive({})
const importRef = ref(null)

const roomTypeMap = {
  NORMAL: '普通多媒体教室',
  MULTIMEDIA: '多媒体教室',
  COMPUTER: '计算机机房',
  LAB: '专业实验室',
  GYM: '体育场地',
}

const classMap = computed(() => Object.fromEntries(classes.value.map(c => [c.id, c.name])))

function className(id) {
  return classMap.value[id] || `#${id}`
}

function weekModeText(row) {
  const map = {
    ALL: '全学期',
    RANGE: `第${row.week_start}~${row.week_end}周`,
    ODD: `单周第${row.week_start}~${row.week_end}周`,
    EVEN: `双周第${row.week_start}~${row.week_end}周`,
    LIST: `自定义:${(row.week_list || []).join(',')}`,
  }
  return map[row.week_mode] || row.week_mode
}

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return rows.value
  return rows.value.filter(r =>
    (r.name && r.name.toLowerCase().includes(k)) ||
    (r.course_no && r.course_no.toLowerCase().includes(k)) ||
    (r.teacher_names && r.teacher_names.some(tn => tn.toLowerCase().includes(k))),
  )
})

async function load() {
  const sid = store.currentSemesterId || undefined
  rows.value = await listCourses(sid)
}

function downloadTemplate() {
  window.open('/api/io/template/courses', '_blank')
}

async function onImport(e) {
  const file = e.target.files[0]
  if (!file) return
  if (!store.currentSemesterId) return ElMessage.warning('请先在右上角选择学期')
  const fd = new FormData()
  fd.append('file', file)
  try {
    const result = await importExcel('courses', fd, store.currentSemesterId)
    if (result.errors?.length) {
      ElMessage.warning(`导入完成 ${result.success} 条，${result.errors.length} 条错误：${result.errors[0]}`)
    } else {
      ElMessage.success(`导入成功 ${result.success} 条`)
    }
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败')
  } finally {
    e.target.value = ''
  }
}

function onWeekModeChange(mode) {
  if (mode === 'RANGE' || mode === 'ODD' || mode === 'EVEN') {
    form.week_start = form.week_start || 1
    form.week_end = form.week_end || 16
  }
}

function openDialog(row) {
  Object.keys(form).forEach(k => delete form[k])
  Object.assign(form, row ? {
    ...row,
    class_ids: [...(row.class_ids || [])],
    teacher_ids: [...(row.teacher_ids || [])],
    week_list: [...(row.week_list || [])],
    credit: Number(row.credit),
  } : {
    semester_id: store.currentSemesterId,
    total_hours: 32,
    weekly_hours: 2,
    block_len: 2,
    week_mode: 'ALL',
    class_ids: [],
    teacher_ids: [],
  })
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入课程名称')
  if (!form.class_ids?.length) return ElMessage.warning('请选择上课班级')
  if (!form.teacher_ids?.length) return ElMessage.warning('请选择授课教师')
  const payload = { ...form }
  payload.credit = Number(payload.credit)
  if (form.id) await updateCourse(form.id, payload)
  else await createCourse(payload)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除课程「${row.name}」？`, '提示', { type: 'warning' })
  await deleteCourse(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  classes.value = await listClasses()
  teachers.value = await listTeachers()
  await load()
})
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

.icon-course {
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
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
  flex-wrap: wrap;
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

.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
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
