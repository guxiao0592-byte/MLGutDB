const explicitApiBase = (process.env.VUE_APP_BASE_API || '').trim().replace(/\/$/, '')
const isProduction = process.env.NODE_ENV === 'production'

const fallbackApiBase = explicitApiBase || (
  isProduction
    ? (typeof window !== 'undefined' ? window.location.origin : '')
    : 'http://127.0.0.1:5001'
)

export const runtimeConfig = {
  isProduction,
  isDevelopment: !isProduction,
  absoluteApiBase: fallbackApiBase,
  axiosBaseURL: explicitApiBase || (isProduction ? '' : fallbackApiBase)
}

export function buildApiUrl(path = '') {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return `${runtimeConfig.absoluteApiBase}${normalizedPath}`
}

export function getStoredAuthToken() {
  return (
    localStorage.getItem('admin_token') ||
    localStorage.getItem('adminToken') ||
    localStorage.getItem('token') ||
    ''
  )
}
