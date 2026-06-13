<template>
  <AppShell v-model="activeView">
    <DashboardView
      v-if="activeView === 'dashboard'"
      :refresh-token="refreshToken"
      @navigate="activeView = $event"
    />
    <AppointmentsView
      v-else-if="activeView === 'appointments'"
      :students="students"
      :coaches="coaches"
      :maintenances="maintenances"
      :refresh-token="refreshToken"
      @changed="refreshAll"
    />
    <MaintenanceView
      v-else-if="activeView === 'maintenance'"
      :coaches="coaches"
      :refresh-token="refreshToken"
      @changed="refreshAll"
    />
    <CoachesView
      v-else-if="activeView === 'coaches'"
      :coaches="coaches"
      @changed="refreshAll"
    />
    <StudentsView
      v-else-if="activeView === 'students'"
      :students="students"
      @changed="refreshAll"
    />
    <StatsView v-else :refresh-token="refreshToken" />
  </AppShell>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import AppShell from './components/AppShell.vue'
import AppointmentsView from './views/AppointmentsView.vue'
import MaintenanceView from './views/MaintenanceView.vue'
import CoachesView from './views/CoachesView.vue'
import DashboardView from './views/DashboardView.vue'
import StatsView from './views/StatsView.vue'
import StudentsView from './views/StudentsView.vue'
import { coachApi, maintenanceApi, studentApi } from './api/modules'

const activeView = ref('dashboard')
const students = ref([])
const coaches = ref([])
const maintenances = ref([])
const refreshToken = ref(0)

async function refreshAll() {
  const [studentList, coachList, maintenanceList] = await Promise.all([
    studentApi.list(),
    coachApi.list(),
    maintenanceApi.list(),
  ])
  students.value = studentList
  coaches.value = coachList
  maintenances.value = maintenanceList
  refreshToken.value += 1
}

onMounted(refreshAll)
</script>
