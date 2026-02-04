import axios, { AxiosError } from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
  }
  return config
})

// Response interceptor for token refresh
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as any
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      
      try {
        const refreshToken = localStorage.getItem('refresh_token')
        if (refreshToken) {
          const response = await axios.post(`${API_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          })
          
          const { access_token, refresh_token } = response.data
          localStorage.setItem('access_token', access_token)
          localStorage.setItem('refresh_token', refresh_token)
          
          originalRequest.headers.Authorization = `Bearer ${access_token}`
          return api(originalRequest)
        }
      } catch (refreshError) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.location.href = '/login'
      }
    }
    
    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  register: (data: { email: string; password: string; full_name: string; organization_name?: string }) =>
    api.post('/auth/register', data),
  
  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),
  
  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  },
  
  getMe: () => api.get('/auth/me'),
  
  changePassword: (data: { current_password: string; new_password: string }) =>
    api.post('/auth/change-password', data),
}

// Organizations API
export const organizationsApi = {
  list: () => api.get('/organizations/'),
  
  get: (orgId: string) => api.get(`/organizations/${orgId}`),
  
  update: (orgId: string, data: any) => api.patch(`/organizations/${orgId}`, data),
  
  listMembers: (orgId: string) => api.get(`/organizations/${orgId}/members`),
  
  inviteMember: (orgId: string, data: { email: string; role: string }) =>
    api.post(`/organizations/${orgId}/members/invite`, data),
  
  removeMember: (orgId: string, memberId: string) =>
    api.delete(`/organizations/${orgId}/members/${memberId}`),
}

// Workflows API
export const workflowsApi = {
  list: (orgId: string, params?: { status?: string; search?: string; page?: number }) =>
    api.get(`/organizations/${orgId}/workflows/`, { params }),
  
  get: (orgId: string, workflowId: string) =>
    api.get(`/organizations/${orgId}/workflows/${workflowId}`),
  
  create: (orgId: string, data: any) =>
    api.post(`/organizations/${orgId}/workflows/`, data),
  
  update: (orgId: string, workflowId: string, data: any) =>
    api.patch(`/organizations/${orgId}/workflows/${workflowId}`, data),
  
  delete: (orgId: string, workflowId: string) =>
    api.delete(`/organizations/${orgId}/workflows/${workflowId}`),
  
  run: (orgId: string, workflowId: string, inputData?: any) =>
    api.post(`/organizations/${orgId}/workflows/${workflowId}/run`, { input_data: inputData }),
  
  listRuns: (orgId: string, workflowId: string, params?: { page?: number; status?: string }) =>
    api.get(`/organizations/${orgId}/workflows/${workflowId}/runs`, { params }),
  
  getRun: (orgId: string, workflowId: string, runId: string) =>
    api.get(`/organizations/${orgId}/workflows/${workflowId}/runs/${runId}`),
}

// Billing API
export const billingApi = {
  getPlans: (orgId: string) => api.get(`/organizations/${orgId}/billing/plans`),
  
  getSubscription: (orgId: string) => api.get(`/organizations/${orgId}/billing/subscription`),
  
  createCheckoutSession: (orgId: string, data: { plan: string; success_url: string; cancel_url: string }) =>
    api.post(`/organizations/${orgId}/billing/checkout`, data),
  
  createPortalSession: (orgId: string, data: { return_url: string }) =>
    api.post(`/organizations/${orgId}/billing/portal`, data),
  
  getUsage: (orgId: string, billingPeriod?: string) =>
    api.get(`/organizations/${orgId}/billing/usage`, { params: { billing_period: billingPeriod } }),
  
  getInvoices: (orgId: string) => api.get(`/organizations/${orgId}/billing/invoices`),
}

// Analytics API
export const analyticsApi = {
  getDashboard: (orgId: string, days?: number) =>
    api.get(`/organizations/${orgId}/analytics/dashboard`, { params: { days } }),
  
  getRunsTimeseries: (orgId: string, days?: number) =>
    api.get(`/organizations/${orgId}/analytics/runs/timeseries`, { params: { days } }),
  
  getTopWorkflows: (orgId: string, days?: number, limit?: number) =>
    api.get(`/organizations/${orgId}/analytics/workflows/top`, { params: { days, limit } }),
  
  getUsageBreakdown: (orgId: string, billingPeriod?: string) =>
    api.get(`/organizations/${orgId}/analytics/usage/breakdown`, { params: { billing_period: billingPeriod } }),
}

// Integrations API
export const integrationsApi = {
  list: (orgId: string) => api.get(`/organizations/${orgId}/integrations/`),
  
  get: (orgId: string, integrationId: string) =>
    api.get(`/organizations/${orgId}/integrations/${integrationId}`),
  
  create: (orgId: string, data: any) =>
    api.post(`/organizations/${orgId}/integrations/`, data),
  
  update: (orgId: string, integrationId: string, data: any) =>
    api.patch(`/organizations/${orgId}/integrations/${integrationId}`, data),
  
  delete: (orgId: string, integrationId: string) =>
    api.delete(`/organizations/${orgId}/integrations/${integrationId}`),
  
  test: (orgId: string, integrationId: string) =>
    api.post(`/organizations/${orgId}/integrations/${integrationId}/test`),
}

// AI API
export const aiApi = {
  generate: (orgId: string, data: { prompt: string; system_prompt?: string; max_tokens?: number }) =>
    api.post(`/organizations/${orgId}/ai/generate`, data),
  
  summarize: (orgId: string, data: { text: string; max_length?: number; style?: string }) =>
    api.post(`/organizations/${orgId}/ai/summarize`, data),
  
  classify: (orgId: string, data: { text: string; categories: string[]; allow_multiple?: boolean }) =>
    api.post(`/organizations/${orgId}/ai/classify`, data),
  
  extract: (orgId: string, data: { text: string; entity_types: string[] }) =>
    api.post(`/organizations/${orgId}/ai/extract`, data),
  
  translate: (orgId: string, data: { text: string; target_language: string; source_language?: string }) =>
    api.post(`/organizations/${orgId}/ai/translate`, data),
  
  sentiment: (orgId: string, data: { text: string; granularity?: string }) =>
    api.post(`/organizations/${orgId}/ai/sentiment`, data),
  
  chat: (orgId: string, data: { messages: Array<{ role: string; content: string }>; max_tokens?: number }) =>
    api.post(`/organizations/${orgId}/ai/chat`, data),
}
