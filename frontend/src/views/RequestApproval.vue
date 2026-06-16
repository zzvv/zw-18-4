<template>
  <div>
    <el-alert v-if="!userStore.isDispatcher" title="无权限访问该页面" type="error" show-icon style="margin-bottom: 16px;" />
    <template v-if="userStore.isDispatcher">
    <div class="toolbar">
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable style="width: 140px;">
        <el-option label="待审核" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已驳回" value="rejected" />
      </el-select>
    </div>
    <el-table :data="filteredList" size="small" border>
      <el-table-column prop="request_no" label="申请单号" width="170" />
      <el-table-column prop="applicant_name" label="申请人" width="100" />
      <el-table-column prop="applicant_dept" label="申请部门" width="120" />
      <el-table-column prop="destination" label="目的地" />
      <el-table-column prop="purpose" label="用车事由" />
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
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending'" size="small" text type="success" @click="openApprove(row)">通过</el-button>
          <el-button v-if="row.status === 'pending'" size="small" text type="danger" @click="openReject(row)">驳回</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="approveVisible" title="审批通过" width="420px">
      <el-alert title="确认通过该用车申请？通过后将自动生成正式调度单。" type="success" :closable="false" show-icon />
      <div class="detail-info">
        <div><strong>申请人：</strong>{{ currentRow?.applicant_name }}</div>
        <div><strong>目的地：</strong>{{ currentRow?.destination }}</div>
        <div><strong>用车事由：</strong>{{ currentRow?.purpose }}</div>
        <div><strong>期望时间：</strong>{{ formatDateTime(currentRow?.expected_time) }}</div>
      </div>
      <template #footer>
        <el-button @click="approveVisible = false">取消</el-button>
        <el-button type="success" @click="submitApprove">确认通过</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="rejectVisible" title="审批驳回" width="480px">
      <el-form :model="rejectForm" label-width="100px" :rules="rejectRules" ref="rejectFormRef">
        <div class="detail-info" style="margin-bottom: 15px;">
          <div><strong>申请人：</strong>{{ currentRow?.applicant_name }}</div>
          <div><strong>目的地：</strong>{{ currentRow?.destination }}</div>
          <div><strong>用车事由：</strong>{{ currentRow?.purpose }}</div>
          <div><strong>期望时间：</strong>{{ formatDateTime(currentRow?.expected_time) }}</div>
        </div>
        <el-form-item label="驳回原因" prop="reject_reason">
          <el-input v-model="rejectForm.reject_reason" type="textarea" :rows="4" placeholder="请输入驳回原因，申请人将根据此原因重新提交申请" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" @click="submitReject">确认驳回</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listCarRequests, reviewCarRequest } from '../api/carRequest.js'

const list = ref([])
const filterStatus = ref('pending')
const approveVisible = ref(false)
const rejectVisible = ref(false)
const currentRow = ref(null)
const currentId = ref(null)
const rejectFormRef = ref(null)
const rejectForm = ref({
  reject_reason: ''
})

const rejectRules = {
  reject_reason: [{ required: true, message: '请输入驳回原因', trigger: 'blur' }]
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

async function load() {
  if (!userStore.isDispatcher) return
  list.value = await listCarRequests({ status: filterStatus.value || undefined })
}

function openApprove(row) {
  if (!userStore.isDispatcher) return
  currentRow.value = row
  currentId.value = row.id
  approveVisible.value = true
}

function openReject(row) {
  if (!userStore.isDispatcher) return
  currentRow.value = row
  currentId.value = row.id
  rejectForm.value = { reject_reason: '' }
  rejectVisible.value = true
}

async function submitApprove() {
  if (!userStore.isDispatcher) return
  await reviewCarRequest(currentId.value, { approved: true })
  ElMessage.success('审批通过，已生成调度单')
  approveVisible.value = false
  await load()
}

async function submitReject() {
  if (!userStore.isDispatcher) return
  if (!rejectFormRef.value) return
  await rejectFormRef.value.validate()
  await reviewCarRequest(currentId.value, { approved: false, reject_reason: rejectForm.value.reject_reason })
  ElMessage.success('已驳回申请')
  rejectVisible.value = false
  await load()
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; }
.detail-info { padding: 15px; background: #f5f7fa; border-radius: 4px; line-height: 2; }
</style>
