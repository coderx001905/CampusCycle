import React, { useState, useEffect, useCallback } from 'react';
import { X, UserCheck, Loader2, Truck, AlertCircle, Phone, Mail } from 'lucide-react';
import { driversApi } from '../../api/drivers';
import { transfersApi } from '../../api/transfers';

export const DriverAssignmentModal = ({ transfer, isOpen, onClose, onSuccess, onShowToast }) => {
  const [drivers, setDrivers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const loadDrivers = useCallback(async () => {
    setIsLoading(true);
    try {
      const res = await driversApi.listDrivers({ page: 1, page_size: 50 });
      setDrivers(res?.data?.items || []);
    } catch (err) {
      onShowToast?.({
        type: 'error',
        title: 'Failed to load drivers',
        message: err.response?.data?.detail || err.message || 'Could not fetch college drivers.',
      });
    } finally {
      setIsLoading(false);
    }
  }, [onShowToast]);

  useEffect(() => {
    if (!isOpen || !transfer) return;
    loadDrivers();
  }, [isOpen, transfer, loadDrivers]);

  if (!isOpen || !transfer) return null;

  const handleAssign = async (driverId) => {
    setIsSubmitting(true);
    try {
      await transfersApi.assignDriver(transfer.id, driverId);
      onShowToast?.({
        type: 'success',
        title: 'Driver Assigned',
        message: `Driver successfully assigned to Batch #${transfer.id}.`,
      });
      onSuccess?.();
      onClose();
    } catch (err) {
      onShowToast?.({
        type: 'error',
        title: 'Assignment Failed',
        message: err.response?.data?.detail || err.message || 'Could not assign driver.',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleUnassign = async () => {
    setIsSubmitting(true);
    try {
      await transfersApi.removeDriver(transfer.id);
      onShowToast?.({
        type: 'info',
        title: 'Driver Removed',
        message: `Driver assignment removed from Batch #${transfer.id}.`,
      });
      onSuccess?.();
      onClose();
    } catch (err) {
      onShowToast?.({
        type: 'error',
        title: 'Action Failed',
        message: err.response?.data?.detail || err.message || 'Could not remove assignment.',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const activeDrivers = drivers.filter((d) => d.is_active);
  const inactiveDrivers = drivers.filter((d) => !d.is_active);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs animate-in fade-in duration-150">
      <div className="relative w-full max-w-lg rounded-2xl border border-ui-border bg-ui-surface p-6 shadow-2xl space-y-5">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-ui-border pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-950/50 dark:text-blue-400">
              <Truck size={20} />
            </div>
            <div>
              <h2 className="font-display font-bold text-lg text-slate-900 dark:text-white">
                Assign Driver to Batch #{transfer.id}
              </h2>
              <p className="text-xs text-ui-text-secondary">
                Quantity: {transfer.quantity} units • Status: {transfer.status}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-ui-subtle hover:text-slate-600 dark:hover:text-slate-200 transition"
          >
            <X size={18} />
          </button>
        </div>

        {/* Current Assignment Status */}
        {transfer.assigned_driver_user_id && (
          <div className="flex items-center justify-between rounded-xl border border-blue-200 dark:border-blue-900/50 bg-blue-50/60 dark:bg-blue-950/30 p-3.5 text-xs text-blue-900 dark:text-blue-200">
            <div className="flex items-center gap-2">
              <UserCheck size={16} className="text-blue-600 dark:text-blue-400 shrink-0" />
              <span>
                Currently Assigned: <strong>Driver #{transfer.assigned_driver_user_id}</strong>
              </span>
            </div>
            {transfer.status === 'preparing' && (
              <button
                type="button"
                onClick={handleUnassign}
                disabled={isSubmitting}
                className="text-xs font-semibold text-rose-600 hover:text-rose-700 dark:text-rose-400 underline transition disabled:opacity-50"
              >
                Unassign Driver
              </button>
            )}
          </div>
        )}

        {/* Driver List */}
        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs font-semibold text-ui-text-muted">
            <span>AVAILABLE CAMPUS DRIVERS</span>
            <span>{activeDrivers.length} active</span>
          </div>

          {isLoading ? (
            <div className="flex items-center justify-center py-8 text-slate-400 text-xs gap-2">
              <Loader2 size={16} className="animate-spin" />
              <span>Loading registered drivers...</span>
            </div>
          ) : drivers.length === 0 ? (
            <div className="rounded-xl border border-dashed border-ui-border p-6 text-center text-xs text-slate-400">
              <AlertCircle size={20} className="mx-auto mb-2 text-slate-300 dark:text-slate-600" />
              No drivers registered for your college yet.
              <p className="mt-1 text-[11px] text-slate-400">
                You can register new drivers under Settings → Drivers.
              </p>
            </div>
          ) : (
            <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
              {activeDrivers.map((driver) => {
                const isCurrent = driver.id === transfer.assigned_driver_user_id;
                return (
                  <div
                    key={driver.id}
                    className={`flex items-center justify-between p-3 rounded-xl border transition ${
                      isCurrent
                        ? 'border-blue-500 bg-blue-50/40 dark:bg-blue-950/30'
                        : 'border-ui-border hover:bg-ui-subtle/40'
                    }`}
                  >
                    <div className="space-y-0.5">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-slate-900 dark:text-white">
                          {driver.name}
                        </span>
                        {isCurrent && (
                          <span className="text-[10px] font-semibold bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300 px-2 py-0.2 rounded-full">
                            Assigned
                          </span>
                        )}
                        <span className="text-[10px] text-slate-400">
                          ({driver.active_assignments_count} active jobs)
                        </span>
                      </div>
                      <div className="flex items-center gap-3 text-[11px] text-slate-500">
                        <span className="flex items-center gap-1">
                          <Mail size={11} /> {driver.email}
                        </span>
                        {driver.phone && (
                          <span className="flex items-center gap-1">
                            <Phone size={11} /> {driver.phone}
                          </span>
                        )}
                      </div>
                    </div>

                    {transfer.status === 'preparing' && !isCurrent && (
                      <button
                        type="button"
                        onClick={() => handleAssign(driver.id)}
                        disabled={isSubmitting}
                        className="py-1.5 px-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs flex items-center gap-1 transition disabled:opacity-50"
                      >
                        {isSubmitting ? <Loader2 size={12} className="animate-spin" /> : 'Assign'}
                      </button>
                    )}
                  </div>
                );
              })}

              {inactiveDrivers.length > 0 && (
                <div className="pt-2">
                  <p className="text-[11px] font-medium text-slate-400 mb-1">Inactive Drivers (Unavailable)</p>
                  {inactiveDrivers.map((driver) => (
                    <div
                      key={driver.id}
                      className="flex items-center justify-between p-2.5 rounded-xl border border-ui-border/50 bg-slate-50 dark:bg-slate-900/30 opacity-60 text-xs"
                    >
                      <span>{driver.name}</span>
                      <span className="text-[10px] text-rose-500 font-semibold">Inactive</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end pt-2 border-t border-ui-border">
          <button
            type="button"
            onClick={onClose}
            className="py-2 px-4 rounded-xl text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
