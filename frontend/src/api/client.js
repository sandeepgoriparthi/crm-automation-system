const API_BASE = import.meta.env.VITE_API_URL || '/api'

async function fetchApi(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`

  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  }

  const response = await fetch(url, config)

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'An error occurred' }))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

// Dashboard API
export const dashboardApi = {
  getMetrics: () => fetchApi('/dashboard/metrics'),
  getPipeline: () => fetchApi('/dashboard/pipeline'),
  getActivity: (limit = 20) => fetchApi(`/dashboard/activity?limit=${limit}`),
  getConversionChart: () => fetchApi('/dashboard/charts/conversion'),
  getLeadsBySource: () => fetchApi('/dashboard/charts/leads-by-source'),
  getLeadsOverTime: (days = 30) => fetchApi(`/dashboard/charts/leads-over-time?days=${days}`),
  getScoreDistribution: () => fetchApi('/dashboard/charts/score-distribution'),
  getWorkflowsSummary: () => fetchApi('/dashboard/workflows/summary'),
  getSyncSummary: () => fetchApi('/dashboard/sync/summary'),
}

// Leads API
export const leadsApi = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString()
    return fetchApi(`/leads?${query}`)
  },
  getById: (id) => fetchApi(`/leads/${id}`),
  create: (data) => fetchApi('/leads', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  update: (id, data) => fetchApi(`/leads/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  }),
  delete: (id) => fetchApi(`/leads/${id}`, {
    method: 'DELETE',
  }),
  score: (id, autoScore = true) => fetchApi(`/leads/${id}/score`, {
    method: 'POST',
    body: JSON.stringify({ auto_score: autoScore }),
  }),
  getByStatus: () => fetchApi('/leads/stats/by-status'),
  getBySource: () => fetchApi('/leads/stats/by-source'),
}

// Workflows API
export const workflowsApi = {
  getAll: (params = {}) => {
    const query = new URLSearchParams(params).toString()
    return fetchApi(`/workflows?${query}`)
  },
  getById: (id) => fetchApi(`/workflows/${id}`),
  create: (data) => fetchApi('/workflows', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  update: (id, data) => fetchApi(`/workflows/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  }),
  delete: (id) => fetchApi(`/workflows/${id}`, {
    method: 'DELETE',
  }),
  toggle: (id) => fetchApi(`/workflows/${id}/toggle`, {
    method: 'PUT',
  }),
  execute: (id, leadId = null) => {
    const query = leadId ? `?lead_id=${leadId}` : ''
    return fetchApi(`/workflows/${id}/execute${query}`, {
      method: 'POST',
    })
  },
  seedDefaults: () => fetchApi('/workflows/seed-defaults', {
    method: 'POST',
  }),
  getTriggerTypes: () => fetchApi('/workflows/triggers/types'),
  getActionTypes: () => fetchApi('/workflows/actions/types'),
}

// Sync API
export const syncApi = {
  run: (data) => fetchApi('/sync/run', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  runBidirectional: (data) => fetchApi('/sync/bidirectional', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  getLogs: (params = {}) => {
    const query = new URLSearchParams(params).toString()
    return fetchApi(`/sync/logs?${query}`)
  },
  getLogById: (id) => fetchApi(`/sync/logs/${id}`),
  getStatus: () => fetchApi('/sync/status'),
  getPlatforms: () => fetchApi('/sync/platforms'),
  getStrategies: () => fetchApi('/sync/strategies'),
  getStats: () => fetchApi('/sync/stats'),
}

export default {
  dashboard: dashboardApi,
  leads: leadsApi,
  workflows: workflowsApi,
  sync: syncApi,
}
