import { useMutation, useQueryClient } from '@tanstack/react-query'
import { syncApi } from '../api/client'
import {
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  ArrowRightLeft
} from 'lucide-react'
import clsx from 'clsx'

const statusConfig = {
  success: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-100' },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-100' },
  pending: { icon: Clock, color: 'text-yellow-500', bg: 'bg-yellow-100' },
  in_progress: { icon: RefreshCw, color: 'text-blue-500', bg: 'bg-blue-100' },
}

export default function SyncStatus({ status, recentSyncs }) {
  const queryClient = useQueryClient()

  const syncMutation = useMutation({
    mutationFn: (data) => syncApi.runBidirectional(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['syncStatus'])
      queryClient.invalidateQueries(['syncLogs'])
      queryClient.invalidateQueries(['leads'])
    },
  })

  const handleSync = (platform) => {
    syncMutation.mutate({ platform })
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'Never'
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">Sync Status</h3>
        <div className="flex gap-2">
          <button
            onClick={() => handleSync('zoho')}
            disabled={syncMutation.isPending}
            className="flex items-center gap-2 px-3 py-1.5 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700 disabled:opacity-50"
          >
            <RefreshCw className={clsx('h-4 w-4', syncMutation.isPending && 'animate-spin')} />
            Sync Zoho
          </button>
          <button
            onClick={() => handleSync('gohighlevel')}
            disabled={syncMutation.isPending}
            className="flex items-center gap-2 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={clsx('h-4 w-4', syncMutation.isPending && 'animate-spin')} />
            Sync GHL
          </button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-500">Total Synced</p>
          <p className="text-2xl font-bold text-gray-900">{status?.total_synced_leads || 0}</p>
        </div>
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-500">Pending Sync</p>
          <p className="text-2xl font-bold text-yellow-600">{status?.pending_sync || 0}</p>
        </div>
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-sm text-gray-500">Last Sync</p>
          <p className="text-sm font-medium text-gray-900">
            {formatDate(status?.last_sync?.created_at)}
          </p>
        </div>
      </div>

      <h4 className="text-sm font-medium text-gray-700 mb-3">Recent Sync Operations</h4>
      <div className="space-y-2">
        {recentSyncs?.slice(0, 5).map((sync) => {
          const config = statusConfig[sync.status] || statusConfig.pending
          const StatusIcon = config.icon

          return (
            <div
              key={sync.id}
              className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
            >
              <div className="flex items-center gap-3">
                <div className={clsx('p-2 rounded-lg', config.bg)}>
                  <StatusIcon className={clsx('h-4 w-4', config.color)} />
                </div>
                <div>
                  <div className="flex items-center gap-2 text-sm font-medium text-gray-900">
                    <span>{sync.source_platform}</span>
                    <ArrowRightLeft className="h-3 w-3 text-gray-400" />
                    <span>{sync.target_platform}</span>
                  </div>
                  <p className="text-xs text-gray-500">
                    {sync.records_processed} records processed
                  </p>
                </div>
              </div>
              <span className="text-xs text-gray-500">
                {formatDate(sync.created_at)}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
