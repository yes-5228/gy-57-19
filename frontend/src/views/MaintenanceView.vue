<template>
  <section class="view">
    <header class="view-header">
      <div>
        <p class="eyebrow">Maintenance</p>
        <h2>车辆维护管理</h2>
      </div>
    </header>

    <div class="split">
      <form class="panel form" @submit.prevent="submit">
        <h3>新建维护记录</h3>
        <label>
          教练/车辆
          <select v-model.number="form.coach_id" required>
            <option value="" disabled>选择教练</option>
            <option v-for="coach in coaches" :key="coach.id" :value="coach.id">
              {{ coach.name }} - {{ coach.car_no }}
            </option>
          </select>
        </label>
        <label>
          开始时间
          <input v-model="form.start_time" type="datetime-local" required />
        </label>
        <label>
          结束时间
          <input v-model="form.end_time" type="datetime-local" required />
        </label>
        <label>
          维护原因
          <textarea v-model="form.reason" rows="3" placeholder="例：定期保养、故障维修等"></textarea>
        </label>
        <button class="primary" type="submit">
          <Car :size="18" />
          提交维护
        </button>
        <div v-if="message" :class="['message', messageKind]">
          <div>{{ message }}</div>
          <div v-if="cancelledHint" class="cancelled-hint">
            <div class="cancelled-title">⚠ 以下预约已被自动取消：</div>
            <ul>
              <li v-for="c in cancelledHint" :key="c.appointment_id">
                {{ c.student_name }} · {{ formatDateTime(c.start_time) }} - {{ formatDateTime(c.end_time) }}
              </li>
            </ul>
          </div>
        </div>
      </form>

      <section class="panel list-panel">
        <h3>维护记录列表</h3>
        <EmptyState v-if="maintenances.length === 0" />
        <table v-else>
          <thead>
            <tr>
              <th>时间</th>
              <th>教练/车辆</th>
              <th>原因</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in maintenances" :key="item.id">
              <td>
                {{ formatDateTime(item.start_time) }}
                <br />
                <small>至 {{ formatDateTime(item.end_time) }}</small>
              </td>
              <td>
                {{ item.coach_name }}
                <br />
                <small>{{ item.car_no }}</small>
              </td>
              <td>{{ item.reason || '-' }}</td>
              <td>
                <span :class="['status-chip', item.status]">{{ statusLabel(item.status) }}</span>
              </td>
              <td>
                <div class="actions">
                  <select
                    class="ghost small"
                    :value="item.status"
                    @change="handleStatusChange(item.id, ($event.target as HTMLSelectElement).value)"
                  >
                    <option value="scheduled">已排期</option>
                    <option value="in_progress">进行中</option>
                    <option value="completed">已完成</option>
                    <option value="cancelled">已取消</option>
                  </select>
                  <button
                    v-if="item.status !== 'in_progress'"
                    class="ghost danger small"
                    @click="remove(item.id)"
                  >
                    <Trash2 :size="14" />
                    删除
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>

    <div v-if="confirmDialog.show" class="modal-overlay" @click.self="confirmDialog.show = false">
      <div class="modal">
        <h3>⚠ 确认取消预约</h3>
        <p>该时段已有以下预约，确认创建维护记录将自动取消这些预约：</p>
        <ul class="confirm-list">
          <li v-for="c in confirmDialog.conflicts" :key="c.appointment_id">
            <strong>{{ c.student_name }}</strong> · {{ formatDateTime(c.start_time) }} - {{ formatDateTime(c.end_time) }}
          </li>
        </ul>
        <div class="modal-actions">
          <button class="ghost" @click="confirmDialog.show = false">取消</button>
          <button class="primary danger-btn" @click="confirmCreate">确认创建并取消预约</button>
        </div>
      </div>
    </div>

    <div v-if="statusConfirmDialog.show" class="modal-overlay" @click.self="statusConfirmDialog.show = false">
      <div class="modal">
        <h3>⚠ 确认激活维护记录</h3>
        <p>将该维护记录改回活跃状态，以下预约将被自动取消：</p>
        <ul class="confirm-list">
          <li v-for="c in statusConfirmDialog.conflicts" :key="c.appointment_id">
            <strong>{{ c.student_name }}</strong> · {{ formatDateTime(c.start_time) }} - {{ formatDateTime(c.end_time) }}
          </li>
        </ul>
        <div class="modal-actions">
          <button class="ghost" @click="statusConfirmDialog.show = false">取消</button>
          <button class="primary danger-btn" @click="confirmStatusChange">确认激活并取消预约</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { Car, Trash2 } from 'lucide-vue-next'
import EmptyState from '../components/EmptyState.vue'
import { maintenanceApi } from '../api/modules'
import { addHours, formatDateTime, toLocalInputValue } from '../utils/date'

const props = defineProps({
  coaches: {
    type: Array,
    default: () => [],
  },
  refreshToken: {
    type: Number,
    default: 0,
  },
})

const emit = defineEmits(['changed'])

const maintenances = ref([])
const message = ref('')
const messageKind = ref('')
const cancelledHint = ref(null)
const initialStart = addHours(new Date(), 24)
const form = reactive({
  coach_id: '',
  start_time: toLocalInputValue(initialStart),
  end_time: toLocalInputValue(addHours(initialStart, 8)),
  reason: '',
})

const confirmDialog = reactive({
  show: false,
  conflicts: [],
})

const statusConfirmDialog = reactive({
  show: false,
  maintenanceId: null,
  newStatus: '',
  conflicts: [],
})

function statusLabel(status) {
  const map = {
    scheduled: '已排期',
    in_progress: '进行中',
    completed: '已完成',
    cancelled: '已取消',
  }
  return map[status] || status
}

function isActiveStatus(status) {
  return status === 'scheduled' || status === 'in_progress'
}

async function load() {
  maintenances.value = await maintenanceApi.list()
}

function showCancelledInfo(result) {
  if (result?.cancelled_appointments?.length) {
    messageKind.value = 'warning'
    cancelledHint.value = result.cancelled_appointments
  }
}

async function submit() {
  message.value = ''
  messageKind.value = ''
  cancelledHint.value = null
  try {
    const payload = {
      ...form,
      start_time: new Date(form.start_time).toISOString(),
      end_time: new Date(form.end_time).toISOString(),
    }

    const preview = await maintenanceApi.preview(payload)

    if (preview?.cancelled_appointments?.length) {
      confirmDialog.conflicts = preview.cancelled_appointments
      confirmDialog.show = true
      return
    }

    await doCreate(payload)
  } catch (error) {
    message.value = error.message
  }
}

async function doCreate(payload) {
  try {
    const result = await maintenanceApi.create(payload)
    message.value = '维护记录已创建'
    messageKind.value = 'success'
    showCancelledInfo(result)
    form.start_time = toLocalInputValue(initialStart)
    form.end_time = toLocalInputValue(addHours(initialStart, 8))
    form.reason = ''
    confirmDialog.show = false
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
  }
}

async function confirmCreate() {
  const payload = {
    ...form,
    start_time: new Date(form.start_time).toISOString(),
    end_time: new Date(form.end_time).toISOString(),
  }
  await doCreate(payload)
}

async function handleStatusChange(maintenanceId, newStatus) {
  message.value = ''
  messageKind.value = ''
  cancelledHint.value = null

  const item = maintenances.value.find((m) => m.id === maintenanceId)
  if (!item) return

  if (!isActiveStatus(item.status) && isActiveStatus(newStatus)) {
    try {
      const preview = await maintenanceApi.preview({
        coach_id: item.coach_id,
        start_time: item.start_time,
        end_time: item.end_time,
      })
      if (preview?.cancelled_appointments?.length) {
        statusConfirmDialog.maintenanceId = maintenanceId
        statusConfirmDialog.newStatus = newStatus
        statusConfirmDialog.conflicts = preview.cancelled_appointments
        statusConfirmDialog.show = true
        return
      }
    } catch {
      // preview failed, fall through to direct update
    }
  }

  await doUpdateStatus(maintenanceId, newStatus)
}

async function doUpdateStatus(maintenanceId, newStatus) {
  try {
    const result = await maintenanceApi.updateStatus(maintenanceId, newStatus)
    message.value = '维护状态已更新'
    messageKind.value = 'success'
    showCancelledInfo(result)
    statusConfirmDialog.show = false
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
  }
}

async function confirmStatusChange() {
  await doUpdateStatus(statusConfirmDialog.maintenanceId, statusConfirmDialog.newStatus)
}

async function remove(id) {
  message.value = ''
  messageKind.value = ''
  cancelledHint.value = null
  try {
    if (!confirm('确认删除该维护记录？')) return
    await maintenanceApi.remove(id)
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
  }
}

onMounted(load)
watch(() => props.refreshToken, load)
</script>

<style scoped>
.message {
  margin: 0;
  word-break: break-word;
}

.message.success {
  color: #0f766e;
}

.message.warning {
  color: #92400e;
  background: #fef3c7;
  border: 1px solid #fde68a;
  padding: 10px 12px;
  border-radius: 6px;
}

.cancelled-hint {
  margin-top: 8px;
}

.cancelled-title {
  font-weight: 600;
  margin-bottom: 4px;
}

.cancelled-hint ul {
  margin: 0;
  padding-left: 20px;
}

.cancelled-hint li {
  margin: 2px 0;
  font-size: 13px;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: #fff;
  border-radius: 10px;
  padding: 24px;
  max-width: 480px;
  width: 90%;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.18);
}

.modal h3 {
  margin: 0 0 12px;
  font-size: 18px;
  color: #92400e;
}

.modal p {
  margin: 0 0 12px;
  color: #334e68;
  font-size: 14px;
}

.confirm-list {
  margin: 0 0 16px;
  padding-left: 20px;
}

.confirm-list li {
  margin: 4px 0;
  font-size: 14px;
  color: #1f2933;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.danger-btn {
  background: #b42318;
}

.danger-btn:hover {
  background: #9a1c14;
}
</style>
