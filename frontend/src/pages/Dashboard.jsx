import { useQuery } from '@tanstack/react-query'
import { dashboardApi } from '../api/client'
import MetricsCard from '../components/MetricsCard'
import LeadPipeline from '../components/LeadPipeline'
import SyncStatus from '../components/SyncStatus'
import {
  ConversionFunnel,
  LeadsBySourceChart,
  ScoreDistributionChart
} from '../components/Charts'
import {
  Users,
  UserCheck,
  Flame,
  TrendingUp,
  Activity,
  Zap
} from 'lucide-react'

export default function Dashboard() {
  const { data: metrics, isLoading: metricsLoading } = useQuery({
    queryKey: ['dashboardMetrics'],
    queryFn: dashboardApi.getMetrics,
  })

  const { data: pipeline } = useQuery({
    queryKey: ['dashboardPipeline'],
    queryFn: dashboardApi.getPipeline,
  })

  const { data: activity } = useQuery({
    queryKey: ['dashboardActivity'],
    queryFn: () => dashboardApi.getActivity(10),
  })

  const { data: conversionData } = useQuery({
    queryKey: ['conversionChart'],
    queryFn: dashboardApi.getConversionChart,
  })

  const { data: sourceData } = useQuery({
    queryKey: ['leadsBySource'],
    queryFn: dashboardApi.getLeadsBySource,
  })

  const { data: scoreData } = useQuery({
    queryKey: ['scoreDistribution'],
    queryFn: dashboardApi.getScoreDistribution,
  })

  const { data: syncStatus } = useQuery({
    queryKey: ['syncStatus'],
    queryFn: dashboardApi.getSyncSummary,
  })

  const { data: workflowsSummary } = useQuery({
    queryKey: ['workflowsSummary'],
    queryFn: dashboardApi.getWorkflowsSummary,
  })

  const formatActivityTime = (timestamp) => {
    if (!timestamp) return ''
    const date = new Date(timestamp)
    const now = new Date()
    const diff = now - date
    const minutes = Math.floor(diff / 60000)

    if (minutes < 1) return 'Just now'
    if (minutes < 60) return `${minutes}m ago`
    if (minutes < 1440) return `${Math.floor(minutes / 60)}h ago`
    return date.toLocaleDateString()
  }

  if (metricsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500">Overview of your CRM automation system</p>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricsCard
          title="Total Leads"
          value={metrics?.total_leads || 0}
          subtitle={`${metrics?.new_this_week || 0} new this week`}
          icon={Users}
          color="blue"
        />
        <MetricsCard
          title="Active Leads"
          value={metrics?.active_leads || 0}
          subtitle="In pipeline"
          icon={UserCheck}
          color="green"
        />
        <MetricsCard
          title="Hot Leads"
          value={metrics?.hot_leads || 0}
          subtitle="Score >= 80"
          icon={Flame}
          color="red"
        />
        <MetricsCard
          title="Conversion Rate"
          value={`${metrics?.conversion_rate || 0}%`}
          subtitle={`${metrics?.converted_leads || 0} converted`}
          icon={TrendingUp}
          color="purple"
        />
      </div>

      {/* Pipeline */}
      {pipeline?.pipeline && (
        <LeadPipeline pipeline={pipeline.pipeline} />
      )}

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {conversionData?.data && (
          <ConversionFunnel data={conversionData.data} />
        )}
        {sourceData?.data && (
          <LeadsBySourceChart data={sourceData.data} />
        )}
      </div>

      {/* Score Distribution */}
      {scoreData?.data && (
        <ScoreDistributionChart data={scoreData.data} />
      )}

      {/* Bottom Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Activity Feed */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Activity className="h-5 w-5 text-blue-600" />
            Recent Activity
          </h3>
          <div className="space-y-3">
            {activity?.activities?.map((item, index) => (
              <div
                key={index}
                className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg"
              >
                <div className={`p-2 rounded-full ${
                  item.type === 'lead_created' ? 'bg-blue-100 text-blue-600' :
                  item.type === 'workflow_executed' ? 'bg-purple-100 text-purple-600' :
                  'bg-green-100 text-green-600'
                }`}>
                  {item.type === 'lead_created' && <Users className="h-4 w-4" />}
                  {item.type === 'workflow_executed' && <Zap className="h-4 w-4" />}
                  {item.type === 'sync_completed' && <Activity className="h-4 w-4" />}
                </div>
                <div className="flex-1">
                  <p className="text-sm text-gray-900">{item.message}</p>
                  <p className="text-xs text-gray-500">{formatActivityTime(item.timestamp)}</p>
                </div>
              </div>
            ))}
            {(!activity?.activities || activity.activities.length === 0) && (
              <p className="text-sm text-gray-500 text-center py-4">No recent activity</p>
            )}
          </div>
        </div>

        {/* Workflows Summary */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Zap className="h-5 w-5 text-purple-600" />
            Workflow Performance
          </h3>
          <div className="grid grid-cols-3 gap-4 mb-4">
            <div className="text-center p-3 bg-gray-50 rounded-lg">
              <p className="text-2xl font-bold text-gray-900">{workflowsSummary?.total_workflows || 0}</p>
              <p className="text-xs text-gray-500">Total</p>
            </div>
            <div className="text-center p-3 bg-green-50 rounded-lg">
              <p className="text-2xl font-bold text-green-600">{workflowsSummary?.active_workflows || 0}</p>
              <p className="text-xs text-gray-500">Active</p>
            </div>
            <div className="text-center p-3 bg-blue-50 rounded-lg">
              <p className="text-2xl font-bold text-blue-600">{workflowsSummary?.total_executions || 0}</p>
              <p className="text-xs text-gray-500">Executions</p>
            </div>
          </div>

          <h4 className="text-sm font-medium text-gray-700 mb-2">Top Workflows</h4>
          <div className="space-y-2">
            {workflowsSummary?.top_workflows?.map((wf) => (
              <div key={wf.id} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                <span className="text-sm text-gray-900">{wf.name}</span>
                <span className="text-sm text-gray-500">{wf.executions} runs</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Sync Status */}
      <SyncStatus
        status={syncStatus}
        recentSyncs={syncStatus?.recent_syncs}
      />
    </div>
  )
}
