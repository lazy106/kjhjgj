import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (data) => api.post('/api/auth/register', data),
  login: (data) => {
    const formData = new URLSearchParams();
    formData.append('username', data.email);
    formData.append('password', data.password);
    return api.post('/api/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  },
  getMe: () => api.get('/api/auth/me'),
};

export const uploadAPI = {
  uploadPDF: (file, password) => {
    const formData = new FormData();
    formData.append('file', file);
    if (password) formData.append('password', password);
    return api.post('/api/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

export const transactionsAPI = {
  getAll: (params) => api.get('/api/transactions', { params }),
  update: (id, data) => api.put(`/api/update/${id}`, data),
  delete: (id) => api.delete(`/api/transactions/${id}`),
  exportCSV: () =>
    api.get('/api/transactions/export/csv', { responseType: 'blob' }),
};

export const insightsAPI = {
  get: () => api.get('/api/insights'),
  chat: (message) => api.post('/api/chat', { message }),
};

export default api;
