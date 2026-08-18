<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-class">
          <el-icon><School /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">行政与教学班级管理</h2>
          <p class="hero-desc">管理专业班级、年级、学生人数及所属院系，作为排课冲突检测与容量匹配的基本单元。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增班级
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
          <span class="table-summary">共 <strong>{{ filtered.length }}</strong> 个班级</span>
        </div>
        <div class="toolbar-right">
          <el-input
            v-model="keyword"
            placeholder="搜索班级名称 / 专业..."
            prefix-icon="Search"
            clearable
            style="width: 260px"
          />
        </div>
      </div>

      <el-table :data="filtered" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="name" label="班级名称" min-width="160">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="student_count" label="学生人数" width="120" align="center">
          <template #default="{ row }">
            <el-tag size="small" type="info">{{ row.student_count || 0 }} 人</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="department" label="所属学院 / 系部" min-width="160" />
        <el-table-column prop="grade" label="入学年级" width="110" align="center" />
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑班级' : '新增班级'" width="480px">
      <el-form :model="form" label-width="85px" style="margin-top: 10px">
        <el-form-item label="班级名称" required>
          <el-input v-model="form.name" placeholder="如 计算机科学与技术2201班" />
        </el-form-item>
        <el-form-item label="学生人数">
          <el-input-number v-model="form.student_count" :min="1" :max="300" style="width:100%" />
        </el-form-item>
        <el-form-item label="所属学院">
          <el-input v-model="form.department" placeholder="如 计算机学院" />
        </el-form-item>
        <el-form-item label="入学年级">
          <el-input v-model="form.grade" placeholder="如 2022级" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存班级</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Download, Plus, School, Upload,
} from '@element-plus/icons-vue'
import {
  createClass, deleteClass, importExcel, listClasses, updateClass,
} from '../api'

const rows = ref([])
const keyword = ref('')
const dialogVisible = ref(false)
const importRef = ref(null)
const form = reactive({ id: 0, name: '', student_count: 40, department: '', grade: '' })

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return rows.value
  return rows.value.filter(r =>
    (r.name && r.name.toLowerCase().includes(k)) ||
    (r.department && r.department.toLowerCase().includes(k)) ||
    (r.grade && r.grade.toLowerCase().includes(k)),
  )
})

async function load() {
  rows.value = await listClasses()
}

function openDialog(row) {
  if (row) {
    Object.assign(form, row)
  } else {
    Object.assign(form, { id: 0, name: '', student_count: 40, department: '', grade: '' })
  }
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入班级名称')
  if (form.id) {
    await updateClass(form.id, form)
  } else {
    await createClass(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除班级「${row.name}」？`, '提示', { type: 'warning' })
  await deleteClass(row.id)
  ElMessage.success('已删除')
  load()
}

async function onImport(e) {
  const file = e.target.files[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await importExcel('classes', fd)
    ElMessage.success(`导入成功：新增 ${res.created} 条，更新 ${res.updated} 条`)
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败')
  } finally {
    e.target.value = ''
  }
}

function downloadTemplate() {
  window.open('/api/io/template/classes', '_blank')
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

.icon-class {
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  box-shadow: 0 4px 10px rgba(99, 102, 241, 0.25);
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

.text-primary {
  color: #2563eb;
}
</style>
