import request from '@/utils/request'

export const searchApi = {
  searchMicroorganisms(params) {
    return request({
      url: '/api/search/microorganisms',
      method: 'get',
      params
    })
  }
}
