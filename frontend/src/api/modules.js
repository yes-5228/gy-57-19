import { api } from './client'

export const dashboardApi = {
  summary: () => api.get('/dashboard/summary'),
  lessonStats: () => api.get('/dashboard/lesson-stats'),
}

export const studentApi = {
  list: () => api.get('/students'),
  create: (payload) => api.post('/students', payload),
}

export const coachApi = {
  list: () => api.get('/coaches'),
  create: (payload) => api.post('/coaches', payload),
  setActive: (id, active) => api.patch(`/coaches/${id}/active?active=${active}`, {}),
}

export const appointmentApi = {
  list: () => api.get('/appointments'),
  create: (payload) => api.post('/appointments', payload),
  cancel: (id, reason) => api.post(`/appointments/${id}/cancel`, { reason }),
}

export const maintenanceApi = {
  list: (params) => api.get('/maintenance', { params }),
  preview: (payload) => api.post('/maintenance', payload, { params: { dry_run: true } }),
  create: (payload) => api.post('/maintenance', payload),
  updateStatus: (id, status) => api.patch(`/maintenance/${id}/status`, { status }),
  remove: (id) => api.delete(`/maintenance/${id}`),
}
