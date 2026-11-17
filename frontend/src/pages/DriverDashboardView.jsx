import React, { useState, useEffect, useCallback } from 'react';
import {
  Truck,
  Package,
  CheckCircle2,
  Clock,
  MapPin,
  Calendar,
  History,
  Send,
  Loader2,
  AlertCircle,
  Phone,
  Mail,
  Building2,
  FileText,
} from 'lucide-react';
import { driversApi } from '../api/drivers';
import { useAuth } from '../context/AuthContext';
import { TransferHistoryModal } from '../components/modals/TransferHistoryModal';

export const DriverDashboardView = ({ onShowToast }) => {
  const { user, college } = useAuth();
  const [transfers, setTransfers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('All');
  const [historyTransferId, setHistoryTransferId] = useState(null);

  // Action states for pickup/delivery
  const [activeActionModal, setActiveActionModal] = useState(null); // { type: 'pickup'|'deliver', transfer: t }
  const [actionNotes, setActionNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchTransfers = useCallback(async () => {
    setIsLoading(true);
    try {
      const params = { page: 1, page_size: 50 };
      if (statusFilter !== 'All') {
        params.status = statusFilter;
      }
      const res = await driversApi.getDriverTransfers(params);
      setTransfers(res?.data?.items || []);
    } catch (err) {
      onShowToast?.({
        type: 'error',
        title: 'Error Loading Transfers',
        message: err.response?.data?.detail || err.message || 'Could not fetch your assigned deliveries.',
      });
    } finally {
      setIsLoading(false);
    }
  }, [statusFilter, onShowToast]);

  useEffect(() => {
    fetchTransfers();
  }, [fetchTransfers]);

  const handleConfirmAction = async (e) => {
    e.preventDefault();
    if (!activeActionModal) return;

    setIsSubmitting(true);
    const { type, transfer } = activeActionModal;
    try {
      if (type === 'pickup') {
        await driversApi.confirmPickup(transfer.id, actionNotes);
        onShowToast?.({
          type: 'success',
          title: 'Pickup Confirmed',
          message: `Batch #${transfer.id} is now dispatched and marked in transit.`,
        });
      } else if (type === 'deliver') {
        await driversApi.confirmDelivery(transfer.id, actionNotes);
        onShowToast?.({
          type: 'success',
          title: 'Delivery Arrival Confirmed',
          message: `Delivery arrival recorded for Batch #${transfer.id}. Recipient inspection pending.`,
        });
      }
      setActiveActionModal(null);
      setActionNotes('');
      await fetchTransfers();
    } catch (err) {
      onShowToast?.({
        type: 'error',
        title: `${type === 'pickup' ? 'Pickup' : 'Delivery'} Failed`,
        message: err.response?.data?.detail || err.message || 'Operation could not be completed.',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  // Metrics counts
  const pendingPickupCount = transfers.filter((t) => t.status === 'preparing').length;
  const inTransitCount = transfers.filter((t) => t.status === 'dispatched').length;
  const completedCount = transfers.filter((t) => ['received', 'completed'].includes(t.status)).length;

  const statusStyles = {
    preparing: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 border-amber-200 dark:border-amber-800',
    dispatched: 'bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300 border-blue-200 dark:border-blue-800',
    received: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
    completed: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800',
    disputed: 'bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 border-rose-200 dark:border-rose-800',
    cancelled: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-400 border-slate-200 dark:border-slate-700',
  };

  return (
    <div className="space-y-7 animate-in fade-in duration-200">
      {/* Header Profile Section */}
      <section className="rounded-2xl border border-ui-border bg-ui-surface p-6 sm:p-7 shadow-sm">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-md">
              <Truck size={28} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">
                  Driver Portal
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-blue-100 text-blue-700 dark:bg-blue-950/80 dark:text-blue-300">
                  Campus Logistics Driver
                </span>
              </div>
              <p className="text-xs text-ui-text-secondary mt-1">
                Welcome, <strong>{user?.name}</strong> • Assigned to {college?.name || 'Your College'}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600 dark:text-slate-300 bg-ui-subtle/50 p-3 rounded-xl border border-ui-border">
            <span className="flex items-center gap-1.5">
              <Mail size={13} className="text-slate-400" />
              {user?.email}
            </span>
            {user?.phone && (
              <>
                <span className="text-slate-300 dark:text-slate-700">•</span>
                <span className="flex items-center gap-1.5">
                  <Phone size={13} className="text-slate-400" />
                  {user.phone}
                </span>
              </>
            )}
          </div>
        </div>
      </section>

      {/* Metrics Row */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-ui-border bg-ui-surface p-5 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-ui-text-muted uppercase">Pending Pickup</p>
            <p className="text-2xl font-bold font-display text-amber-600 dark:text-amber-400 mt-1">
              {pendingPickupCount}
            </p>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 dark:bg-amber-950/50 text-amber-600">
            <Clock size={20} />
          </div>
        </div>

        <div className="rounded-2xl border border-ui-border bg-ui-surface p-5 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-ui-text-muted uppercase">In Transit</p>
            <p className="text-2xl font-bold font-display text-blue-600 dark:text-blue-400 mt-1">
              {inTransitCount}
            </p>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 dark:bg-blue-950/50 text-blue-600">
            <Truck size={20} />
          </div>
        </div>

        <div className="rounded-2xl border border-ui-border bg-ui-surface p-5 shadow-xs flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-ui-text-muted uppercase">Delivered</p>
            <p className="text-2xl font-bold font-display text-emerald-600 dark:text-emerald-400 mt-1">
              {completedCount}
            </p>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600">
            <CheckCircle2 size={20} />
          </div>
        </div>
      </section>

      {/* Filter Tabs */}
      <section className="flex items-center gap-2 flex-wrap">
        {[
          { id: 'All', label: 'All Jobs' },
          { id: 'preparing', label: 'Ready for Pickup' },
          { id: 'dispatched', label: 'In Transit' },
          { id: 'completed', label: 'Completed' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setStatusFilter(tab.id)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
              statusFilter === tab.id
                ? 'bg-blue-600 text-white shadow-sm'
                : 'bg-ui-surface border border-ui-border text-slate-600 dark:text-slate-300 hover:bg-ui-subtle'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </section>

      {/* Deliveries List */}
      <section className="rounded-2xl border border-ui-border bg-ui-surface shadow-sm overflow-hidden">
        <div className="p-5 border-b border-ui-border flex items-center justify-between">
          <h2 className="font-display font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
            <Package size={18} className="text-blue-600" />
            <span>Assigned Shipments</span>
          </h2>
          <span className="text-xs font-semibold text-ui-text-muted">
            {transfers.length} {transfers.length === 1 ? 'record' : 'records'}
          </span>
        </div>

        {isLoading ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3 text-slate-400">
            <Loader2 size={24} className="animate-spin text-blue-600" />
            <span className="text-xs font-medium">Loading your assigned transfers...</span>
          </div>
        ) : transfers.length === 0 ? (
          <div className="p-16 text-center text-slate-400 space-y-2">
            <Truck size={32} className="mx-auto text-slate-300 dark:text-slate-600 mb-1" />
            <p className="text-sm font-semibold">No assigned transfers found</p>
            <p className="text-xs text-slate-500">
              When college representatives assign transfer batches to you, they will appear here.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-ui-border">
            {transfers.map((t) => {
              const isPreparing = t.status === 'preparing';
              const isDispatched = t.status === 'dispatched';

              return (
                <article
                  key={t.id}
                  className="p-5 sm:p-6 hover:bg-ui-subtle/30 transition-colors flex flex-col md:flex-row justify-between items-start md:items-center gap-4"
                >
                  <div className="space-y-2 flex-1 min-w-0">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="font-bold text-slate-900 dark:text-white text-base">
                        Batch #{t.id}
                      </span>
                      <span className="text-xs text-slate-400">• Request #{t.request_id}</span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${
                          statusStyles[t.status] || 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {t.status.replace('_', ' ')}
                      </span>
                    </div>

                    {/* Route Details */}
                    <div className="flex flex-wrap items-center gap-3 text-xs text-slate-700 dark:text-slate-300 font-medium">
                      <span className="flex items-center gap-1 text-slate-500">
                        <Package size={13} /> Quantity: <strong className="text-slate-900 dark:text-white">{t.quantity} units</strong>
                      </span>
                      <span>•</span>
                      <span className="flex items-center gap-1 text-blue-600 dark:text-blue-400">
                        <MapPin size={13} /> From College #{t.source_college_id}
                      </span>
                      <span>→</span>
                      <span className="flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
                        <Building2 size={13} /> To College #{t.destination_college_id}
                      </span>
                      {t.pickup_or_delivery_date && (
                        <>
                          <span>•</span>
                          <span className="flex items-center gap-1 text-slate-400 text-[11px]">
                            <Calendar size={12} />
                            {new Date(t.pickup_or_delivery_date).toLocaleDateString()}
                          </span>
                        </>
                      )}
                    </div>

                    {t.dispatch_notes && (
                      <p className="text-xs text-slate-500 italic bg-ui-subtle p-2 rounded-lg inline-block max-w-xl">
                        Note: {t.dispatch_notes}
                      </p>
                    )}
                  </div>

                  {/* Action Buttons */}
                  <div className="flex items-center gap-2 shrink-0 self-end md:self-center">
                    <button
                      onClick={() => setHistoryTransferId(t.id)}
                      className="p-2 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg text-xs font-semibold flex items-center gap-1 transition"
                      title="View audit timeline"
                    >
                      <History size={16} />
                    </button>

                    {/* Pickup Button */}
                    {isPreparing && (
                      <button
                        onClick={() => setActiveActionModal({ type: 'pickup', transfer: t })}
                        className="py-2 px-4 bg-amber-600 hover:bg-amber-700 text-white rounded-xl text-xs font-semibold shadow-xs flex items-center gap-1.5 transition"
                      >
                        <Send size={13} />
                        <span>Confirm Pickup</span>
                      </button>
                    )}

                    {/* Delivery Button */}
                    {isDispatched && (
                      <button
                        onClick={() => setActiveActionModal({ type: 'deliver', transfer: t })}
                        className="py-2 px-4 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-semibold shadow-xs flex items-center gap-1.5 transition"
                      >
                        <CheckCircle2 size={13} />
                        <span>Confirm Delivery Arrival</span>
                      </button>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      {/* Confirmation Modal */}
      {activeActionModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs animate-in fade-in duration-150">
          <div className="relative w-full max-w-md rounded-2xl border border-ui-border bg-ui-surface p-6 shadow-2xl space-y-4">
            <div className="flex items-center gap-3 pb-2 border-b border-ui-border">
              <div
                className={`flex h-10 w-10 items-center justify-center rounded-xl text-white ${
                  activeActionModal.type === 'pickup' ? 'bg-amber-600' : 'bg-blue-600'
                }`}
              >
                {activeActionModal.type === 'pickup' ? <Send size={20} /> : <CheckCircle2 size={20} />}
              </div>
              <div>
                <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
                  {activeActionModal.type === 'pickup' ? 'Confirm Batch Pickup' : 'Confirm Delivery Arrival'}
                </h3>
                <p className="text-xs text-ui-text-secondary">
                  Batch #{activeActionModal.transfer.id} • {activeActionModal.transfer.quantity} units
                </p>
              </div>
            </div>

            <form onSubmit={handleConfirmAction} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Optional Notes
                </label>
                <textarea
                  rows={3}
                  value={actionNotes}
                  onChange={(e) => setActionNotes(e.target.value)}
                  placeholder={
                    activeActionModal.type === 'pickup'
                      ? 'e.g. Loaded onto logistics van; clean condition.'
                      : 'e.g. Delivered to campus receiving bay; handed to campus receiving agent.'
                  }
                  className="w-full rounded-xl border border-ui-border bg-ui-canvas p-3 text-xs focus:outline-hidden focus:ring-2 focus:ring-ui-accent/20"
                />
              </div>

              {activeActionModal.type === 'deliver' && (
                <div className="rounded-xl bg-blue-50/70 dark:bg-blue-950/40 p-3 text-[11px] text-blue-800 dark:text-blue-300 flex items-start gap-2">
                  <AlertCircle size={15} className="shrink-0 mt-0.5 text-blue-600 dark:text-blue-400" />
                  <span>
                    Confirming delivery arrival notifies the destination college representative that the batch has physically arrived. The receiving representative will then perform condition and quantity inspection.
                  </span>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2 border-t border-ui-border">
                <button
                  type="button"
                  onClick={() => {
                    setActiveActionModal(null);
                    setActionNotes('');
                  }}
                  className="py-2 px-3.5 rounded-xl font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className={`py-2 px-4 rounded-xl font-semibold text-white shadow-xs transition flex items-center gap-1.5 disabled:opacity-50 ${
                    activeActionModal.type === 'pickup'
                      ? 'bg-amber-600 hover:bg-amber-700'
                      : 'bg-blue-600 hover:bg-blue-700'
                  }`}
                >
                  {isSubmitting ? (
                    <Loader2 size={13} className="animate-spin" />
                  ) : activeActionModal.type === 'pickup' ? (
                    'Confirm Pickup'
                  ) : (
                    'Confirm Delivery'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* History Modal */}
      {historyTransferId && (
        <TransferHistoryModal
          transferId={historyTransferId}
          onClose={() => setHistoryTransferId(null)}
          onShowToast={onShowToast}
        />
      )}
    </div>
  );
};
