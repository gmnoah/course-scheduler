<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-teacher">
          <el-icon><UserFilled /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">任课教师档案管理</h2>
          <p class="hero-desc">维护教师基本档案、工号、所属教研室及职称信息，支持 Excel 批量导入。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增教师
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
          <span class="table-summary">共 <strong>{{ filtered.length }}</strong> 位教师</span>
        </div>
        <div class="toolbar-right">
          <el-input
            v-model="keyword"
            placeholder="搜索姓名 / 工号 / 教研室..."
            prefix-icon="Search"
            clearable
            style="width: 260px"
          />
        </div>
      </div>

      <el-table :data="filtered" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="name" label="教师姓名" width="130">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="emp_no" label="教工号" width="120" align="center" />
        <el-table-column prop="department" label="所属教研室 / 院系" min-width="160" />
        <el-table-column prop="title" label="职称" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ row.title || '专任教师' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="email" label="联系邮箱" min-width="160" />
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '在任' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">停用</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑教师档案' : '新增教师档案'" width="480px">
      <el-form :model="form" label-width="85px" style="margin-top: 10px">
        <el-form-item label="姓名" required>
          <el-input v-model="form.name" placeholder="请输入教师姓名" />
        </el-form-item>
        <el-form-item label="教工号">
          <el-input v-model="form.emp_no" placeholder="如 T1001" />
        </el-form-item>
        <el-form-item label="教研室">
          <el-input v-model="form.department" placeholder="如 软件工程教研室" />
        </el-form-item>
        <el-form-item label="职称">
          <el-select v-model="form.title" style="width: 100%">
            <el-option v-for="t in ['教授', '副教授', '讲师', '助教', '实验师']" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="联系邮箱">
          <el-input v-model="form.email" placeholder="name@univ.edu.cn" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存档案</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Download, Plus, Upload, UserFilled,
} from '@element-plus/icons-vue'
import {
  createTeacher, deleteTeacher, importExcel, listTeachers, updateTeacher,
} from '../api'

const rows = ref([])
const keyword = ref('')
const dialogVisible = ref(false)
const importRef = ref(null)
const form = reactive({ id: 0, name: '', emp_no: '', department: '', title: '讲师', email: '' })

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return rows.value
  return rows.value.filter(r =>
    (r.name && r.name.toLowerCase().includes(k)) ||
    (r.emp_no && r.emp_no.toLowerCase().includes(k)) ||
    (r.department && r.department.toLowerCase().includes(k)),
  )
})

async function load() {
  rows.value = await listTeachers()
}

function openDialog(row) {
  if (row) {
    Object.assign(form, row)
  } else {
    Object.assign(form, { id: 0, name: '', emp_no: '', department: '', title: '讲师', email: '' })
  }
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入姓名')
  if (form.id) {
    await updateTeacher(form.id, form)
  } else {
    await createTeacher(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认停用教师「${row.name}」？`, '提示', { type: 'warning' })
  await deleteTeacher(row.id)
  ElMessage.success('已停用')
  load()
}

async function onImport(e) {
  const file = e.target.files[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await importExcel('teachers', fd)
    ElMessage.success(`导入成功：新增 ${res.created} 条，更新 ${res.updated} 条`)
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败')
  } finally {
    e.target.value = ''
  }
}

function downloadTemplate() {
  window.open('/api/io/template/teachers', '_blank')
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

.icon-teacher {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  box-shadow: 0 4px 10px rgba(16, 185, 129, 0.25);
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
