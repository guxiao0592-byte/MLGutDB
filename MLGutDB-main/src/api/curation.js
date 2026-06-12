import request from '@/utils/request'

export const curationApi = {
  getSummary() {
    return request({
      url: '/api/curation/summary',
      method: 'get'
    })
  },

  getIndex(params = {}) {
    return request({
      url: '/api/curation/index',
      method: 'get',
      params
    })
  },

  getFoodIntersections(params = {}) {
    return request({
      url: '/api/curation/food-intersections',
      method: 'get',
      params
    })
  }
}
