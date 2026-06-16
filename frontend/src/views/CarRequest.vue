<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openCreate()">提交用车申请</el-button>
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable style="width: 140px; margin-left: 12px;">
        <el-option label="待审核" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已驳回" value="rejected" />
      </el-select>
    </div>
    <el-table :data="filteredList" size="small" border>
      <el-table-column prop="request_no" label="申请单号" width="170" />
      <el-table-column prop="applicant_name" label="申请人" width="100" />
      <el-table-column prop="destination" label="目的地" />
      <el-table-column prop="purpose" label="用车事由" />
      <el-table-column prop="applicant_dept" label="申请部门" width="120" />
      <el-table-column label="期望时间" width="170">
        <template #default="{ row }">{{ formatDateTime(row.expected_time) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="驳回原因" show-overflow-tooltip>
        <template #default="{ row }">
          <span v-if="row.status === 'rejected'" style="color: #f56c6c;">{{ row.reject_reason }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="关联调度单" width="130">
        <template #default="{ row }">
          <el-tag v-if="row.dispatch_order" type="success" size="small">{{ row.dispatch_order.order_no }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="申请时间" width="170">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button v-if="isMine(row) && (row.status === 'pending' || row.status === 'rejected')" size="small" text type="primary" @click="openEdit(row)">修改</el-button>
          <el-button v-if="isMine(row) && row.status !== 'approved'" size="small" text type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createVisible" :title="editId ? '修改用车申请' : '提交用车申请'" width="520px">
      <el-form :model="form" label-width="100px" :rules="rules" ref="formRef">
        <el-form-item label="目的地" prop="destination">
          <el-input v-model="form.destination" placeholder="请输入目的地" />
        </el-form-item>
        <el-form-item label="用车事由" prop="purpose">
          <el-input v-model="form.purpose" type="textarea" :rows="3" placeholder="请输入用车事由" />
        </el-form-item>
        <el-form-item label="申请部门">
          <el-input v-model="form.applicant_dept" placeholder="请输入申请部门（选填）" />
        </el-form-item>
        <el-form-item label="期望时间" prop="expected_time">
          <el-date-picker v-model="form.expected_time" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" placeholder="选择期望用车时间" />
        </el-form-item>
        <el-alert v-if="rejectReason" :title="'上次驳回原因：' + rejectReason" type="error" :closable="false" show-icon style="margin-bottom: 10px;" />
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '../stores/user.js'
import { listCarRequests, createCarRequest, updateCarRequest, deleteCarRequest } from '../api/carRequest.js'

const userStore = useUserStore()
const list = ref([])
const filterStatus = ref('')
const createVisible = ref(false)
const formRef = ref(null)
const editId = ref(null)
const rejectReason = ref('')
const form = ref({
  destination: '',
  purpose: '',
  applicant_dept: '',
  expected_time: ''
})

const rules = {
  destination: [{ required: true, message: '请输入目的地', trigger: 'blur' }],
  purpose: [{ required: true, message: '请输入用车事由', trigger: 'blur' }],
  expected_time: [{ required: true, message: '请选择期望时间', trigger: 'change' }]
}

const filteredList = computed(() => {
  if (!filterStatus.value) return list.value
  return list.value.filter(d => d.status === filterStatus.value)
})

function statusText(s) {
  const map = { pending: '待审核', approved: '已通过', rejected: '已驳回' }
  return map[s] || s
}
function statusType(s) {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger' }
  return map[s] || 'info'
}
function formatDateTime(dt) {
  if (!dt) return '-'
  return new Date(dt).toLocaleString('zh-CN')
}

function isMine(row) {
  if (!userStore.userInfo) return false
  return row.applicant_id === userStore.userInfo.id
}

async function load() {
  list.value = await listCarRequests({ mine: true })
}

function openCreate() {
  editId.value = null
  rejectReason.value = ''
  form.value = {
    destination: '',
    purpose: '',
    applicant_dept: '',
    expected_time: ''
  }
  createVisible.value = true
}

function openEdit(row) {
  if (!isMine(row)) return
  editId.value = row.id
  rejectReason.value = row.reject_reason || ''
  form.value = {
    destination: row.destination,
    purpose: row.purpose,
    applicant_dept: row.applicant_dept || '',
    expected_time: row.expected_time
  }
  createVisible.value = true
}

async function submitForm() {
  if (!formRef.value) return
  await formRef.value.validate()
  if (editId.value) {
    await updateCarRequest(editId.value, form.value)
    ElMessage.success('修改成功，已重新提交审核')
  } else {
    await createCarRequest(form.value)
    ElMessage.success('申请提交成功')
  }
  createVisible.value = false
  await load()
}

async function handleDelete(row) {
  if (!isMine(row)) return
  try {
    await ElMessageBox.confirm('确定要删除该申请吗？', '确认', { type: 'warning' })
    await deleteCarRequest(row.id)
    ElMessage.success('删除成功')
    await load()
  } catch (e) {}
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; }
</style>
