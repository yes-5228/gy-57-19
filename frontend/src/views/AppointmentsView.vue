<template>
  <section class="view">
    <header class="view-header">
      <div>
        <p class="eyebrow">Booking</p>
        <h2>练车预约</h2>
      </div>
    </header>

    <div class="split">
      <form class="panel form" @submit.prevent="submit">
        <h3>新建预约</h3>
        <label>
          学员
          <select v-model.number="form.student_id" required>
            <option value="" disabled>选择学员</option>
            <option v-for="student in students" :key="student.id" :value="student.id">
              {{ student.name }}（剩余 {{ student.remaining_hours }}h）
            </option>
          </select>
        </label>
        <label>
          教练
          <select v-model.number="form.coach_id" required>
            <option value="" disabled>选择教练</option>
            <option v-for="coach in activeCoaches" :key="coach.id" :value="coach.id">
              {{ coach.name }} - {{ coach.car_no }}
              <template v-if="getCoachMaintenances(coach.id).length > 0">
                （车辆近期有维护）
              </template>
            </option>
          </select>
        </label>
        <div v-if="selectedCoachMaintenances.length > 0" class="hint-block">
          <p class="hint-title"><Car :size="14" /> 该教练车辆即将或正在维护：</p>
          <ul class="hint-list">
            <li v-for="m in selectedCoachMaintenances" :key="m.id">
              {{ formatDateTime(m.start_time) }} - {{ formatDateTime(m.end_time) }}
              <span class="hint-tag">{{ m.status === 'in_progress' ? '进行中' : '已排期' }}</span>
              <span v-if="m.reason"> · {{ m.reason }}</span>
            </li>
          </ul>
        </div>
        <label>
          日期
          <input v-model="form.date" type="date" :min="minDate" required />
        </label>
        <div class="time-row">
          <label>
            开始时间
            <select v-model="form.start_time_slot" required :disabled="!form.coach_id || !form.date">
              <option value="" disabled>选择开始时间</option>
              <option
                v-for="slot in startTimeSlots"
                :key="slot.value"
                :value="slot.value"
                :disabled="slot.disabled"
                :title="slot.title || ''"
              >
                {{ slot.label }}<span v-if="slot.disabled">（{{ slot.reason }}）</span>
              </option>
            </select>
          </label>
          <label>
            结束时间
            <select v-model="form.end_time_slot" required :disabled="!form.start_time_slot">
              <option value="" disabled>选择结束时间</option>
              <option
                v-for="slot in endTimeSlots"
                :key="slot.value"
                :value="slot.value"
                :disabled="slot.disabled"
                :title="slot.title || ''"
              >
                {{ slot.label }}<span v-if="slot.disabled">（{{ slot.reason }}）</span>
              </option>
            </select>
          </label>
        </div>
        <p class="legend">
          <span class="legend-item"><em class="slot-maintenance"></em>维护时段不可选</span>
          <span class="legend-item"><em class="slot-booked"></em>已有预约不可选</span>
        </p>
        <button class="primary" type="submit" :disabled="!canSubmit">
          <CalendarCheck :size="18" />
          提交预约
        </button>
        <p v-if="message" :class="['message', messageKind]">{{ message }}</p>
      </form>

      <section class="panel list-panel">
        <h3>预约列表</h3>
        <EmptyState v-if="appointments.length === 0" />
        <table v-else>
          <thead>
            <tr>
              <th>时间</th>
              <th>学员</th>
              <th>教练</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in appointments" :key="item.id">
              <td>{{ formatDateTime(item.start_time) }} - {{ formatDateTime(item.end_time) }}</td>
              <td>{{ item.student_name }}</td>
              <td>{{ item.coach_name }}</td>
              <td><StatusBadge :status="item.status" /></td>
              <td>
                <button
                  class="ghost danger"
                  :disabled="item.status !== 'booked'"
                  @click="cancel(item.id)"
                >
                  <XCircle :size="16" />
                  取消
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { CalendarCheck, Car, XCircle } from 'lucide-vue-next'
import EmptyState from '../components/EmptyState.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { appointmentApi } from '../api/modules'
import { addHours, formatDateTime } from '../utils/date'

const props = defineProps({
  students: {
    type: Array,
    default: () => [],
  },
  coaches: {
    type: Array,
    default: () => [],
  },
  maintenances: {
    type: Array,
    default: () => [],
  },
  refreshToken: {
    type: Number,
    default: 0,
  },
})

const emit = defineEmits(['changed'])

const appointments = ref([])
const message = ref('')
const messageKind = ref('')

const tomorrow = addHours(new Date(), 24)
tomorrow.setMinutes(0, 0, 0)

function pad(n: number) {
  return n.toString().padStart(2, '0')
}

function toDateInput(date: Date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

const minDate = toDateInput(new Date())

const form = reactive({
  student_id: '',
  coach_id: '',
  date: toDateInput(tomorrow),
  start_time_slot: '',
  end_time_slot: '',
})

const activeCoaches = computed(() => props.coaches.filter((coach) => coach.active))

function _isOverlap(start1: Date, end1: Date, start2: Date, end2: Date): boolean {
  return start1 < end2 && end1 > start2
}

function getCoachMaintenances(coachId: number): any[] {
  return props.maintenances.filter(
    (m) => m.coach_id === coachId && (m.status === 'scheduled' || m.status === 'in_progress')
  )
}

const selectedCoachMaintenances = computed(() => {
  if (!form.coach_id) return []
  return getCoachMaintenances(form.coach_id)
})

const coachBookedAppointments = computed(() => {
  if (!form.coach_id) return []
  return appointments.value.filter(
    (a) => a.coach_id === form.coach_id && a.status === 'booked'
  )
})

const DAY_START_HOUR = 6
const DAY_END_HOUR = 22
const SLOT_MINUTES = 60

function generateSlotList() {
  const slots: { value: string; label: string }[] = []
  for (let hour = DAY_START_HOUR; hour <= DAY_END_HOUR; hour++) {
    slots.push({ value: `${pad(hour)}:00`, label: `${pad(hour)}:00` })
  }
  return slots
}

const allSlots = generateSlotList()

function slotToDateTime(dateStr: string, timeStr: string): Date {
  const [y, m, d] = dateStr.split('-').map(Number)
  const [h, mi] = timeStr.split(':').map(Number)
  return new Date(y, m - 1, d, h, mi, 0, 0)
}

function getSlotInfo(slotValue: string, dateStr: string, coachId: number, mode: 'start' | 'end', minSlotValue?: string) {
  const result = {
    value: slotValue,
    label: allSlots.find((s) => s.value === slotValue)?.label || slotValue,
    disabled: false,
    reason: '',
    title: '',
  }
  if (!coachId || !dateStr) return result

  if (mode === 'end' && minSlotValue) {
    const [mh, mm] = minSlotValue.split(':').map(Number)
    const [sh, sm] = slotValue.split(':').map(Number)
    const slotMin = sh * 60 + sm
    const minVal = mh * 60 + mm + SLOT_MINUTES
    if (slotMin < minVal) {
      result.disabled = true
      result.reason = '需晚于开始时间'
      return result
    }
  }

  const slotDate = slotToDateTime(dateStr, slotValue)
  const slotEnd = new Date(slotDate.getTime() + SLOT_MINUTES * 60 * 1000)

  for (const m of getCoachMaintenances(coachId)) {
    const mStart = new Date(m.start_time)
    const mEnd = new Date(m.end_time)
    if (_isOverlap(slotDate, slotEnd, mStart, mEnd)) {
      result.disabled = true
      result.reason = '维护中'
      result.title = `${formatDateTime(m.start_time)} - ${formatDateTime(m.end_time)} ${m.reason || '车辆维护'}`
      return result
    }
  }

  for (const a of coachBookedAppointments.value) {
    const aStart = new Date(a.start_time)
    const aEnd = new Date(a.end_time)
    if (_isOverlap(slotDate, slotEnd, aStart, aEnd)) {
      result.disabled = true
      result.reason = '已预约'
      result.title = `${a.student_name} 已预约该时段`
      return result
    }
  }

  if (mode === 'start') {
    const now = new Date()
    if (slotDate <= now) {
      result.disabled = true
      result.reason = '已过时段'
      return result
    }
  }

  return result
}

const startTimeSlots = computed(() => {
  if (!form.coach_id || !form.date) {
    return allSlots.map((s) => ({
      value: s.value,
      label: s.label,
      disabled: false,
      reason: '',
      title: '',
    }))
  }
  return allSlots
    .filter((s) => s.value !== `${pad(DAY_END_HOUR)}:00`)
    .map((s) => getSlotInfo(s.value, form.date, form.coach_id, 'start'))
})

const endTimeSlots = computed(() => {
  if (!form.start_time_slot || !form.coach_id || !form.date) {
    return allSlots.map((s) => ({
      value: s.value,
      label: s.label,
      disabled: false,
      reason: '',
      title: '',
    }))
  }
  return allSlots
    .filter((s) => s.value !== `${pad(DAY_START_HOUR)}:00`)
    .map((s) => getSlotInfo(s.value, form.date, form.coach_id, 'end', form.start_time_slot))
})

const canSubmit = computed(() => {
  if (!form.student_id || !form.coach_id || !form.date || !form.start_time_slot || !form.end_time_slot) return false
  const start = slotToDateTime(form.date, form.start_time_slot)
  const end = slotToDateTime(form.date, form.end_time_slot)
  if (end <= start) return false
  return true
})

watch(
  () => [form.date, form.coach_id, form.start_time_slot, form.end_time_slot],
  () => {
    if (!form.coach_id || !form.date) {
      form.start_time_slot = ''
      form.end_time_slot = ''
      return
    }
    if (form.start_time_slot) {
      const startInfo = startTimeSlots.value.find((s) => s.value === form.start_time_slot)
      if (startInfo?.disabled) form.start_time_slot = ''
    }
    if (!form.start_time_slot) form.end_time_slot = ''
    if (form.end_time_slot) {
      const endInfo = endTimeSlots.value.find((s) => s.value === form.end_time_slot)
      if (endInfo?.disabled) form.end_time_slot = ''
    }
  },
  { immediate: true }
)

async function load() {
  appointments.value = await appointmentApi.list()
}

async function submit() {
  message.value = ''
  messageKind.value = ''
  try {
    const start = slotToDateTime(form.date, form.start_time_slot)
    const end = slotToDateTime(form.date, form.end_time_slot)
    await appointmentApi.create({
      student_id: form.student_id,
      coach_id: form.coach_id,
      start_time: start.toISOString(),
      end_time: end.toISOString(),
    })
    message.value = '预约已创建'
    messageKind.value = 'success'
    form.start_time_slot = ''
    form.end_time_slot = ''
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
    messageKind.value = ''
  }
}

async function cancel(id) {
  message.value = ''
  messageKind.value = ''
  try {
    await appointmentApi.cancel(id, '前端操作取消')
    message.value = '预约已取消'
    messageKind.value = 'success'
    await load()
    emit('changed')
  } catch (error) {
    message.value = error.message
    messageKind.value = ''
  }
}

onMounted(load)
watch(() => props.refreshToken, load)
</script>

<style scoped>
.time-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.time-row label {
  margin: 0;
}

.legend {
  margin: -4px 0 0;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  color: #627d98;
  font-size: 12px;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.legend-item em {
  width: 12px;
  height: 12px;
  display: inline-block;
  border-radius: 3px;
  border: 1px solid #d9e2ec;
  font-style: normal;
}

.slot-maintenance {
  background: #fee2e2;
}

.slot-booked {
  background: #e0e7ff;
}

select option:disabled {
  color: #b42318;
  text-decoration: line-through;
  background: #fff1f2;
  opacity: 0.7;
}

.message.success {
  color: #0f766e;
}
</style>
