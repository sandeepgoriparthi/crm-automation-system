import { useMutation, useQueryClient } from '@tanstack/react-query'
import { workflowsApi } from '../api/client'
import {
  Play,
  Pause,
  Trash2,
  Activity,
  Clock
} from 'lucide-react'
import clsx from 'clsx'

const triggerIcons = {
  lead_created: '🆕',
  lead_updated: '✏️',
  score_threshold: '📊',
  status_changed: '🔄',
  time_based: '⏰',
}

export default function WorkflowList({ workflows }) {
  const queryClient = useQueryClient()

  const toggleMutation = useMutation({
    mutationFn: (id) => workflowsApi.toggle(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['workflows'])
    },
  })

  const executeMutation = useMutation({
    mutationFn: (id) => workflowsApi.execute(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['workflows'])
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id) => workflowsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['workflows'])
    },
  })

  const handleDelete = (id) => {
    if (confirm('Are you sure you want to delete this workflow?')) {
      deleteMutation.mutate(id)
    }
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
    <div className="space-y-4">
      {workflows.map((workflow) => (
        <div
          key={workflow.id}
          className={clsx(
            'bg-white rounded-xl shadow-sm border p-5 transition-all',
            workflow.is_active ? 'border-green-200' : 'border-gray-200 opacity-75'
          )}
        >
          <div className="flex items-start justify-between">
            <div className="flex items-start gap-4">
              <div className={clsx(
                'p-3 rounded-lg text-2xl',
                workflow.is_active ? 'bg-green-100' : 'bg-gray-100'
              )}>
                {triggerIcons[workflow.trigger_type] || '⚡'}
              </div>

              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-gray-900">{workflow.name}</h3>
                  <span className={clsx(
                    'px-2 py-0.5 rounded-full text-xs font-medium',
                    workflow.is_active
                      ? 'bg-green-100 text-green-700'
                      : 'bg-gray-100 text-gray-600'
                  )}>
                    {workflow.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>

                <p className="text-sm text-gray-500 mt-1">{workflow.description}</p>

                <div className="flex items-center gap-4 mt-3 text-sm text-gray-500">
                  <span className="flex items-center gap-1">
                    <Activity className="h-4 w-4" />
                    {workflow.execution_count} runs
                  </span>
                  <span className="flex items-center gap-1">
                    <Clock className="h-4 w-4" />
                    Last: {formatDate(workflow.last_run)}
                  </span>
                </div>

                <div className="flex flex-wrap gap-2 mt-3">
                  <span className="px-2 py-1 bg-purple-100 text-purple-700 rounded text-xs">
                    Trigger: {workflow.trigger_type?.replace('_', ' ')}
                  </span>
                  <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">
                    {workflow.actions?.length || 0} actions
                  </span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => executeMutation.mutate(workflow.id)}
                disabled={executeMutation.isPending}
                className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                title="Run workflow"
              >
                <Play className="h-5 w-5" />
              </button>

              <button
                onClick={() => toggleMutation.mutate(workflow.id)}
                disabled={toggleMutation.isPending}
                className={clsx(
                  'p-2 rounded-lg transition-colors',
                  workflow.is_active
                    ? 'text-yellow-600 hover:bg-yellow-50'
                    : 'text-green-600 hover:bg-green-50'
                )}
                title={workflow.is_active ? 'Pause workflow' : 'Activate workflow'}
              >
                {workflow.is_active ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5" />}
              </button>

              <button
                onClick={() => handleDelete(workflow.id)}
                disabled={deleteMutation.isPending}
                className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                title="Delete workflow"
              >
                <Trash2 className="h-5 w-5" />
              </button>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
