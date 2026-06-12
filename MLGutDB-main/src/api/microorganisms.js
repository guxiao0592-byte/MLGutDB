import request from '@/utils/request'

export const microorganismsApi = {
  getList(params = {}) {
    return request({
      url: '/api/microorganisms',
      method: 'get',
      params
    })
  },

  getAllList(params = {}) {
    return request({
      url: '/api/microorganisms',
      method: 'get',
      params: {
        page_size: -1,
        ...params
      }
    })
  },

  getDetail(id) {
    return request({
      url: `/api/microorganisms/${id}`,
      method: 'get'
    })
  },

  getEnrichment(id) {
    return request({
      url: `/api/microorganisms/${id}/enrichment`,
      method: 'get'
    })
  },

  getProfile(name) {
    return request({
      url: '/api/microorganism-profile',
      method: 'get',
      params: { name }
    })
  },

  create(data) {
    return request({
      url: '/api/microorganisms',
      method: 'post',
      data
    })
  },

  update(id, data) {
    return request({
      url: `/api/microorganisms/${id}`,
      method: 'put',
      data
    })
  },

  delete(id) {
    return request({
      url: `/api/microorganisms/${id}`,
      method: 'delete'
    })
  },

  batchDelete(ids) {
    return request({
      url: '/api/microorganisms/batch',
      method: 'delete',
      data: { ids }
    })
  }
}
