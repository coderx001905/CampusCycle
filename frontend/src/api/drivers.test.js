import { test, describe, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import apiClient from './client.js';
import { driversApi } from './drivers.js';
import { transfersApi } from './transfers.js';

describe('Drivers API Client Module', () => {
  let originalGet;
  let originalPost;
  let originalPatch;
  let originalDelete;

  beforeEach(() => {
    originalGet = apiClient.get;
    originalPost = apiClient.post;
    originalPatch = apiClient.patch;
    originalDelete = apiClient.delete;
  });

  afterEach(() => {
    apiClient.get = originalGet;
    apiClient.post = originalPost;
    apiClient.patch = originalPatch;
    apiClient.delete = originalDelete;
  });

  test('createDriver invokes POST /colleges/me/drivers with correct payload', async () => {
    let capturedUrl = null;
    let capturedBody = null;
    apiClient.post = async (url, data) => {
      capturedUrl = url;
      capturedBody = data;
      return { data: { success: true, data: { id: 10, name: data.name, role: 'driver' } } };
    };

    const payload = { name: 'Dan Driver', email: 'dan@example.edu', password: 'Password123!', phone: '+1-555-0100' };
    const res = await driversApi.createDriver(payload);

    assert.equal(capturedUrl, '/colleges/me/drivers');
    assert.deepEqual(capturedBody, payload);
    assert.equal(res.success, true);
    assert.equal(res.data.id, 10);
  });

  test('listDrivers invokes GET /colleges/me/drivers with params', async () => {
    let capturedUrl = null;
    let capturedConfig = null;
    apiClient.get = async (url, config) => {
      capturedUrl = url;
      capturedConfig = config;
      return { data: { success: true, data: { items: [], total: 0 } } };
    };

    const res = await driversApi.listDrivers({ page: 2, page_size: 10 });
    assert.equal(capturedUrl, '/colleges/me/drivers');
    assert.deepEqual(capturedConfig, { params: { page: 2, page_size: 10 } });
    assert.equal(res.success, true);
  });

  test('getDriver invokes GET /colleges/me/drivers/:id', async () => {
    let capturedUrl = null;
    apiClient.get = async (url) => {
      capturedUrl = url;
      return { data: { success: true, data: { id: 42, name: 'Dave' } } };
    };

    const res = await driversApi.getDriver(42);
    assert.equal(capturedUrl, '/colleges/me/drivers/42');
    assert.equal(res.data.id, 42);
  });

  test('updateDriver invokes PATCH /colleges/me/drivers/:id', async () => {
    let capturedUrl = null;
    let capturedBody = null;
    apiClient.patch = async (url, data) => {
      capturedUrl = url;
      capturedBody = data;
      return { data: { success: true, data: { id: 42, ...data } } };
    };

    const res = await driversApi.updateDriver(42, { name: 'Dave Updated' });
    assert.equal(capturedUrl, '/colleges/me/drivers/42');
    assert.deepEqual(capturedBody, { name: 'Dave Updated' });
    assert.equal(res.data.name, 'Dave Updated');
  });

  test('updateDriverStatus invokes PATCH /colleges/me/drivers/:id/status', async () => {
    let capturedUrl = null;
    let capturedBody = null;
    apiClient.patch = async (url, data) => {
      capturedUrl = url;
      capturedBody = data;
      return { data: { success: true, data: { id: 42, is_active: false } } };
    };

    const res = await driversApi.updateDriverStatus(42, false);
    assert.equal(capturedUrl, '/colleges/me/drivers/42/status');
    assert.deepEqual(capturedBody, { is_active: false });
    assert.equal(res.data.is_active, false);
  });

  test('getDriverTransfers invokes GET /driver/transfers', async () => {
    let capturedUrl = null;
    let capturedConfig = null;
    apiClient.get = async (url, config) => {
      capturedUrl = url;
      capturedConfig = config;
      return { data: { success: true, data: { items: [], total: 0 } } };
    };

    const res = await driversApi.getDriverTransfers({ status: 'preparing' });
    assert.equal(capturedUrl, '/driver/transfers');
    assert.deepEqual(capturedConfig, { params: { status: 'preparing' } });
    assert.equal(res.success, true);
  });

  test('confirmPickup invokes POST /driver/transfers/:id/pickup', async () => {
    let capturedUrl = null;
    let capturedBody = null;
    apiClient.post = async (url, data) => {
      capturedUrl = url;
      capturedBody = data;
      return { data: { success: true, data: { id: 7, status: 'dispatched' } } };
    };

    const res = await driversApi.confirmPickup(7, 'Picked up from loading dock');
    assert.equal(capturedUrl, '/driver/transfers/7/pickup');
    assert.deepEqual(capturedBody, { notes: 'Picked up from loading dock' });
    assert.equal(res.data.status, 'dispatched');
  });

  test('confirmDelivery invokes POST /driver/transfers/:id/deliver', async () => {
    let capturedUrl = null;
    let capturedBody = null;
    apiClient.post = async (url, data) => {
      capturedUrl = url;
      capturedBody = data;
      return { data: { success: true, data: { id: 7, status: 'dispatched' } } };
    };

    const res = await driversApi.confirmDelivery(7, 'Delivered to gate');
    assert.equal(capturedUrl, '/driver/transfers/7/deliver');
    assert.deepEqual(capturedBody, { notes: 'Delivered to gate' });
    assert.equal(res.data.status, 'dispatched');
  });

  test('assignDriver and removeDriver on transfersApi invoke correct endpoints', async () => {
    let postUrl = null;
    let postBody = null;
    let deleteUrl = null;

    apiClient.post = async (url, data) => {
      postUrl = url;
      postBody = data;
      return { data: { success: true, data: { id: 15, assigned_driver_user_id: data.driver_id } } };
    };
    apiClient.delete = async (url) => {
      deleteUrl = url;
      return { data: { success: true, data: { id: 15, assigned_driver_user_id: null } } };
    };

    const assignRes = await transfersApi.assignDriver(15, 88);
    assert.equal(postUrl, '/transfers/15/assign-driver');
    assert.deepEqual(postBody, { driver_id: 88 });
    assert.equal(assignRes.data.assigned_driver_user_id, 88);

    const removeRes = await transfersApi.removeDriver(15);
    assert.equal(deleteUrl, '/transfers/15/assign-driver');
    assert.equal(removeRes.data.assigned_driver_user_id, null);
  });
});
