import request from '@/utils/request'

export const analysisApi = {
  getEnrichment(params = {}) {
    return request({
      url: '/api/analysis/enrichment',
      method: 'get',
      params
    })
  },

  getNetwork(params = {}) {
    return request({
      url: '/api/analysis/network',
      method: 'get',
      params,
      timeout: 120000
    })
  },

  getProfileDataset(params = {}) {
    return request({
      url: '/api/analysis/profile-dataset',
      method: 'get',
      params
    })
  },

  getFullProfileDataset(params = {}) {
    return request({
      url: '/api/analysis/profile-dataset',
      method: 'get',
      params: {
        page_size: -1,
        ...params
      }
    })
  },

  trainClassification(data = {}) {
    return request({
      url: '/api/analysis/classification/train',
      method: 'post',
      data
    })
  },

  predictClassification(data = {}) {
    return request({
      url: '/api/analysis/classification/predict',
      method: 'post',
      data
    })
  },

  runClustering(data = {}) {
    return request({
      url: '/api/analysis/clustering',
      method: 'post',
      data
    })
  }
}
