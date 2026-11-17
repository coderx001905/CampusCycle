import apiClient from './client.js';

export const driversApi = {
  // College Representative endpoints
  async createDriver(data) {
    const res = await apiClient.post('/colleges/me/drivers', data);
    return res.data;
  },

  async listDrivers(params = {}) {
    const res = await apiClient.get('/colleges/me/drivers', { params });
    return res.data;
  },

  async getDriver(driverId) {
    const res = await apiClient.get(`/colleges/me/drivers/${driverId}`);
    return res.data;
  },

  async updateDriver(driverId, data) {
    const res = await apiClient.patch(`/colleges/me/drivers/${driverId}`, data);
    return res.data;
  },

  async updateDriverStatus(driverId, isActive) {
    const res = await apiClient.patch(`/colleges/me/drivers/${driverId}/status`, { is_active: isActive });
    return res.data;
  },

  // Driver endpoints
  async getDriverTransfers(params = {}) {
    const res = await apiClient.get('/driver/transfers', { params });
    return res.data;
  },

  async getDriverTransfer(transferId) {
    const res = await apiClient.get(`/driver/transfers/${transferId}`);
    return res.data;
  },

  async confirmPickup(transferId, notes = null) {
    const res = await apiClient.post(`/driver/transfers/${transferId}/pickup`, notes ? { notes } : {});
    return res.data;
  },

  async confirmDelivery(transferId, notes = null) {
    const res = await apiClient.post(`/driver/transfers/${transferId}/deliver`, notes ? { notes } : {});
    return res.data;
  },
};

export default driversApi;
