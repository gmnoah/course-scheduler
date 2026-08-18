<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-room">
          <el-icon><OfficeBuilding /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">教学场地与教室资源</h2>
          <p class="hero-desc">维护全校多媒体教室、机房、实验室及阶梯教室的座位容量与楼宇分布。</p>
        </div>
      </div>

      <div class="hero-right">
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增教室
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
          <span class="table-summary">共 <strong>{{ filtered.length }}</strong> 间教室场地</span>
        </div>
        <div class="toolbar-right">
          <el-input
            v-model="keyword"
            placeholder="搜索教室名称 / 教学楼..."
            prefix-icon="Search"
            clearable
            style="width: 260px"
          />
        </div>
      </div>

      <el-table :data="filtered" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="name" label="教室名称" min-width="160">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="building" label="所属教学楼" min-width="140" />
        <el-table-column prop="capacity" label="容纳座位" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ row.capacity }} 座</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="room_type" label="场地类型" width="130" align="center">
          <template #default="{ row }">
            <el-tag size="small">{{ row.room_type || '普通教室' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '可用' : '维修停用' }}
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

    <!-- 弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑教室' : '新增教室'" width="480px">
      <el-form :model="form" label-width="85px" style="margin-top: 10px">
        <el-form-item label="教室名称" required>
          <el-input v-model="form.name" placeholder="如 逸夫楼301" />
        </el-form-item>
        <el-form-item label="教学楼">
          <el-input v-model="form.building" placeholder="如 第一教学楼" />
        </el-form-item>
        <el-form-item label="容纳座位" required>
          <el-input-number v-model="form.capacity" :min="10" :max="500" style="width:100%" />
        </el-form-item>
        <el-form-item label="场地类型">
          <el-select v-model="form.room_type" style="width:100%">
            <el-option v-for="t in ['普通多媒体教室', '阶梯大教室', '计算机机房', '专业实验室', '智慧研讨室']" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存教室</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Download, OfficeBuilding, Plus, Upload,
} from '@element-plus/icons-vue'
import {
  createClassroom, deleteClassroom, importExcel, listClassrooms, updateClassroom,
} from '../api'

const rows = ref([])
const keyword = ref('')
const dialogVisible = ref(false)
const importRef = ref(null)
const form = reactive({ id: 0, name: '', building: '', capacity: 60, room_type: '普通多媒体教室' })

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return rows.value
  return rows.value.filter(r =>
    (r.name && r.name.toLowerCase().includes(k)) ||
    (r.building && r.building.toLowerCase().includes(k)) ||
    (r.room_type && r.room_type.toLowerCase().includes(k)),
  )
})

async function load() {
  rows.value = await listClassrooms()
}

function openDialog(row) {
  if (row) {
    Object.assign(form, row)
  } else {
    Object.assign(form, { id: 0, name: '', building: '', capacity: 60, room_type: '普通多媒体教室' })
  }
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入教室名称')
  if (form.id) {
    await updateClassroom(form.id, form)
  } else {
    await createClassroom(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认停用教室「${row.name}」？`, '提示', { type: 'warning' })
  await deleteClassroom(row.id)
  ElMessage.success('已停用')
  load()
}

async function onImport(e) {
  const file = e.target.files[0]
  if (!file) return
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await importExcel('classrooms', fd)
    ElMessage.success(`导入成功：新增 ${res.created} 条，更新 ${res.updated} 条`)
    load()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败')
  } finally {
    e.target.value = ''
  }
}

function downloadTemplate() {
  window.open('/api/io/template/classrooms', '_blank')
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

.icon-room {
  background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
  box-shadow: 0 4px 10px rgba(245, 158, 11, 0.25);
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
