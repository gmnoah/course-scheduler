<template>
  <div class="data-page-container">
    <div class="page-hero-header">
      <div class="hero-left">
        <div class="hero-icon-badge icon-week-blackout">
          <el-icon><Calendar /></el-icon>
        </div>
        <div>
          <h2 class="hero-title">特殊周次与周期性禁排管理</h2>
          <p class="hero-desc">针对期末考试周、全校校运会、实训周或国家法定节假日设置指定周次/时段禁排。</p>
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
        <el-button type="primary" class="primary-btn" @click="openDialog()">
          <el-icon><Plus /></el-icon> 新增周禁排
        </el-button>
      </div>
    </div>

    <div class="panel-card">
      <el-table :data="rows" border stripe class="modern-table">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="name" label="禁排规则名称" min-width="180">
          <template #default="{ row }">
            <strong class="text-primary">{{ row.name }}</strong>
          </template>
        </el-table-column>
        <el-table-column label="生效周次区间" width="150" align="center">
          <template #default="{ row }">
            <el-tag size="small" type="warning">
              第 {{ row.week_start }}{{ row.week_end > row.week_start ? `~${row.week_end}` : '' }} 周
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="生效星期" width="130" align="center">
          <template #default="{ row }">
            <span>{{ row.day_of_week ? dayName(row.day_of_week) : '全周生效' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="禁排节次" width="150" align="center">
          <template #default="{ row }">
            <span>{{ row.period_start ? `第 ${row.period_start}~${row.period_end || row.period_start} 节` : '整天不排' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDialog(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑周禁排' : '新增周禁排'" width="480px">
      <el-form :model="form" label-width="90px" style="margin-top: 10px">
        <el-form-item label="规则名称" required>
          <el-input v-model="form.name" placeholder="如 第18周考务停课 / 校运会" />
        </el-form-item>
        <el-row :gutter="14">
          <el-col :span="12">
            <el-form-item label="起始周次" required>
              <el-input-number v-model="form.week_start" :min="1" :max="40" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="结束周次" required>
              <el-input-number v-model="form.week_end" :min="1" :max="40" style="width:100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="指定星期">
          <el-select v-model="form.day_of_week" clearable placeholder="不选表示整周 5 天全部禁排" style="width:100%">
            <el-option v-for="d in [1, 2, 3, 4, 5, 6, 7]" :key="d" :label="dayName(d)" :value="d" />
          </el-select>
        </el-form-item>
        <el-form-item label="指定节次">
          <div style="display:flex; gap:8px; width:100%; align-items:center">
            <el-input-number v-model="form.period_start" :min="1" :max="12" placeholder="起始节" style="flex:1" />
            <span>~</span>
            <el-input-number v-model="form.period_end" :min="1" :max="12" placeholder="结束节" style="flex:1" />
          </div>
          <div style="color:#64748b; font-size:11.5px; margin-top:4px">留空表示该日全天禁止排课</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存规则</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Calendar, Plus } from '@element-plus/icons-vue'
import {
  createWeekBlackout, deleteWeekBlackout, listSemesters, listWeekBlackouts, updateWeekBlackout,
} from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const semesters = ref([])
const selectedSemesterId = ref(0)
const rows = ref([])
const dialogVisible = ref(false)
const form = reactive({ id: 0, name: '', week_start: 18, week_end: 18, day_of_week: null, period_start: null, period_end: null })

const dayName = (d) => ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][d - 1]

async function load() {
  if (!selectedSemesterId.value) return
  rows.value = await listWeekBlackouts(selectedSemesterId.value)
}

function openDialog(row) {
  if (row) {
    Object.assign(form, row)
  } else {
    Object.assign(form, { id: 0, name: '', week_start: 18, week_end: 18, day_of_week: null, period_start: null, period_end: null })
  }
  dialogVisible.value = true
}

async function onSave() {
  if (!form.name) return ElMessage.warning('请输入规则名称')
  const payload = { ...form, semester_id: selectedSemesterId.value }
  if (form.id) {
    await updateWeekBlackout(form.id, payload)
  } else {
    await createWeekBlackout(payload)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除周禁排规则「${row.name}」？`, '提示', { type: 'warning' })
  await deleteWeekBlackout(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  semesters.value = await listSemesters()
  if (store.currentSemesterId) selectedSemesterId.value = store.currentSemesterId
  else if (semesters.value.length) selectedSemesterId.value = semesters.value[0].id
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

.icon-week-blackout {
  background: linear-gradient(135deg, #ea580c 0%, #c2410c 100%);
  box-shadow: 0 4px 10px rgba(234, 88, 12, 0.25);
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

.text-primary { color: #2563eb; }
</style>
