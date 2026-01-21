import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { syncApi } from '../api/client'
import {
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  ArrowRightLeft,
  Filter
} from 'lucide-react'
import clsx from 'clsx'

const statusConfig = {
  success: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-100', label: 'Success' },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-100', label: 'Failed' },
  pending: { icon: Clock, color: 'text-yellow-500', bg: 'bg-yellow-100', label: 'Pending' },
  in_progress: { icon: RefreshCw, color: 'text-blue-500', bg: 'bg-blue-100', label: 'In Progress' },
  conflict: { icon: XCircle, color: 'text-orange-500', bg: 'bg-orange-100', label: 'Conflict' },
}

export default function SyncLogs() {
  const [statusFilter, setStatusFilter] = useState('')
  const [platformFilter, setPlatformFilter] = useState('')
  const queryClient = useQueryClient()

  const { data: logs, isLoading } = useQuery({
    queryKey: ['syncLogs', statusFilter, platformFilter],
    queryFn: () => syncApi.getLogs({
      status: statusFilter || undefined,
      platform: platformFilter || undefined,
      limit: 100
    }),
  })

  const { data: stats } = useQuery({
    queryKey: ['syncStats'],
    queryFn: syncApi.getStats,
  })

  const { data: platforms } = useQuery({
    queryKey: ['syncPlatforms'],
    queryFn: syncApi.getPlatforms,
  })

  const syncMutation = useMutation({
    mutationFn: (data) => syncApi.runBidirectional(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['syncLogs'])
      queryClient.invalidateQueries(['syncStats'])
      queryClient.invalidateQueries(['leads'])
    },
  })

  const formatDate = (dateString) => {
    if (!dateString) return '-'
    return new Date(dateString).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    })
  }

  const formatDuration = (start, end) => {
    if (!start || !end) return '-'
    const duration = new Date(end) - new Date(start)
    if (duration < 1000) return `${duration}ms`
    return `${(duration / 1000).toFixed(1)}s`
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Sync Logs</h1>
          <p className="text-gray-500">Track data synchronization across platforms</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => syncMutation.mutate({ platform: 'zoho' })}
            disabled={syncMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={clsx('h-5 w-5', syncMutation.isPending && 'animate-spin')} />
            Sync Zoho
          </button>
          <button
            onClick={() => syncMutation.mutate({ platform: 'gohighlevel' })}
            disabled={syncMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={clsx('h-5 w-5', syncMutation.isPending && 'animate-spin')} />
            Sync GHL
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
          <p className="text-sm text-gray-500">Total Syncs</p>
          <p className="text-2xl font-bold text-gray-900">{stats?.total_syncs || 0}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
          <p className="text-sm text-gray-500">Successful</p>
          <p className="text-2xl font-bold text-green-600">{stats?.successful_syncs || 0}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
          <p className="text-sm text-gray-500">Failed</p>
          <p className="text-2xl font-bold text-red-600">{stats?.failed_syncs || 0}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
          <p className="text-sm text-gray-500">Success Rate</p>
          <p className="text-2xl font-bold text-blue-600">{stats?.success_rate || 0}%</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Filter className="h-5 w-5 text-gray-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value="">All Status</option>
            <option value="success">Success</option>
            <option value="failed">Failed</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
          </select>

          <select
            value={platformFilter}
            onChange={(e) => setPlatformFilter(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value="">All Platforms</option>
            {platforms?.platforms?.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Logs Table */}
      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Direction
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Records
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Results
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Started
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Duration
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {logs?.logs?.map((log) => {
                const config = statusConfig[log.status] || statusConfig.pending
                const StatusIcon = config.icon

                return (
                  <tr key={log.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <div className={clsx('p-1.5 rounded-full', config.bg)}>
                          <StatusIcon className={clsx('h-4 w-4', config.color)} />
                        </div>
                        <span className="text-sm font-medium text-gray-900">
                          {config.label}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2 text-sm text-gray-900">
                        <span className={clsx(
                          'px-2 py-0.5 rounded text-xs',
                          log.source_platform === 'zoho' ? 'bg-red-100 text-red-700' :
                          log.source_platform === 'gohighlevel' ? 'bg-blue-100 text-blue-700' :
                          'bg-gray-100 text-gray-700'
                        )}>
                          {log.source_platform}
                        </span>
                        <ArrowRightLeft className="h-4 w-4 text-gray-400" />
                        <span className={clsx(
                          'px-2 py-0.5 rounded text-xs',
                          log.target_platform === 'zoho' ? 'bg-red-100 text-red-700' :
                          log.target_platform === 'gohighlevel' ? 'bg-blue-100 text-blue-700' :
                          'bg-gray-100 text-gray-700'
                        )}>
                          {log.target_platform}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {log.records_processed}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex gap-2 text-xs">
                        <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded">
                          {log.records_created} created
                        </span>
                        <span className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded">
                          {log.records_updated} updated
                        </span>
                        {log.records_failed > 0 && (
                          <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded">
                            {log.records_failed} failed
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatDate(log.created_at)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatDuration(log.created_at, log.completed_at)}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>

          {(!logs?.logs || logs.logs.length === 0) && (
            <div className="p-12 text-center">
              <p className="text-gray-500">No sync logs yet</p>
              <p className="text-sm text-gray-400 mt-1">
                Start a sync operation to see logs here
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
