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
            <div class="cancelled-title">⚠ 该时段已有预约，已自动取消：</div>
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
                    v-if="item.status !== 'completed' && item.status !== 'cancelled'"
                    class="ghost small"
                    :value="item.status"
                    @change="updateStatus(item.id, ($event.target as HTMLSelectElement).value)"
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
const cancelledHint = ref<any[] | null>(null)
const initialStart = addHours(new Date(), 24)
const form = reactive({
  coach_id: '',
  start_time: toLocalInputValue(initialStart),
  end_time: toLocalInputValue(addHours(initialStart, 8)),
  reason: '',
})

function statusLabel(status: string) {
  const map: Record<string, string> = {
    scheduled: '已排期',
    in_progress: '进行中',
    completed: '已完成',
    cancelled: '已取消',
  }
  return map[status] || status
}

async function load() {
  maintenances.value = await maintenanceApi.list()
}

async function submit() {
  message.value = ''
  messageKind.value = ''
  cancelledHint.value = null
  try {
    const result: any = await maintenanceApi.create({
      ...form,
      start_time: new Date(form.start_time).toISOString(),
      end_time: new Date(form.end_time).toISOString(),
    })
    message.value = '维护记录已创建'
    messageKind.value = 'success'
    if (result?.cancelled_appointments?.length) {
      messageKind.value = 'warning'
      cancelledHint.value = result.cancelled_appointments
    }
    form.start_time = toLocalInputValue(initialStart)
    form.end_time = toLocalInputValue(addHours(initialStart, 8))
    form.reason = ''
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
  }
}

async function updateStatus(id: number, status: string) {
  message.value = ''
  messageKind.value = ''
  cancelledHint.value = null
  try {
    const result: any = await maintenanceApi.updateStatus(id, status)
    message.value = '维护状态已更新'
    messageKind.value = 'success'
    if (result?.cancelled_appointments?.length) {
      messageKind.value = 'warning'
      cancelledHint.value = result.cancelled_appointments
    }
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
  }
}

async function remove(id: number) {
  message.value = ''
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
</style>
