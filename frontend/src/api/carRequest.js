import request from './request.js'

export function listCarRequests(params) {
  return request.get('/car-requests', { params })
}

export function getCarRequest(id) {
  return request.get(`/car-requests/${id}`)
}

export function createCarRequest(data) {
  return request.post('/car-requests', data)
}

export function updateCarRequest(id, data) {
  return request.put(`/car-requests/${id}`, data)
}

export function deleteCarRequest(id) {
  return request.delete(`/car-requests/${id}`)
}

export function reviewCarRequest(id, data) {
  return request.post(`/car-requests/${id}/review`, data)
}
