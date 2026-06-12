import request from '@/utils/request'

export const ragApi = {
  getHealth() {
    return request({
      url: '/api/rag/health',
      method: 'get'
    })
  },

  askQuestion(data = {}) {
    return request({
      url: '/api/rag/ask',
      method: 'post',
      data,
      timeout: 120000
    })
  },

  debugQuestion(data = {}) {
    return request({
      url: '/api/rag/debug',
      method: 'post',
      data,
      timeout: 120000
    })
  },

  getMicroorganismAdvice(params = {}) {
    return request({
      url: '/api/rag/advice',
      method: 'get',
      params
    })
  }
}
