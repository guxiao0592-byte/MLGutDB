// src/utils/request.js
import axios from 'axios'
import { Message } from 'element-ui'
import { getStoredAuthToken, runtimeConfig } from '@/utils/runtimeConfig'

const service = axios.create({
    baseURL: runtimeConfig.axiosBaseURL,
    timeout: 30000
})

function summarizeResponsePayload(payload) {
    if (Array.isArray(payload)) {
        return { type: 'array', length: payload.length }
    }

    if (payload && typeof payload === 'object') {
        const summary = {}
        if (Object.prototype.hasOwnProperty.call(payload, 'success')) {
            summary.success = payload.success
        }
        if (Array.isArray(payload.data)) {
            summary.dataLength = payload.data.length
        }
        if (payload.pagination) {
            summary.pagination = payload.pagination
        }
        if (payload.meta) {
            summary.meta = payload.meta
        }
        if (payload.status) {
            summary.status = payload.status
        }
        return Object.keys(summary).length ? summary : payload
    }

    return payload
}

service.interceptors.request.use(
    config => {
        const token = getStoredAuthToken()
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }

        if (runtimeConfig.isDevelopment) {
            console.log('发送请求:', config.method, config.url, config.params || config.data)
        }
        return config
    },
    error => {
        if (runtimeConfig.isDevelopment) {
            console.error('请求错误:', error)
        }
        return Promise.reject(error)
    }
)

service.interceptors.response.use(
    response => {
        if (runtimeConfig.isDevelopment) {
            console.log('收到响应:', summarizeResponsePayload(response.data))
        }
        return response.data
    },
    error => {
        if (runtimeConfig.isDevelopment) {
            console.error('响应错误:', error)
        }
        Message({
            message: error.response?.data?.error || error.response?.data?.message || error.message || '请求错误',
            type: 'error',
            duration: 5 * 1000
        })
        return Promise.reject(error)
    }
)

export default service
