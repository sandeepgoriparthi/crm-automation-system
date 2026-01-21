import clsx from 'clsx'

const stageColors = {
  new: { bg: 'bg-blue-500', light: 'bg-blue-100' },
  contacted: { bg: 'bg-yellow-500', light: 'bg-yellow-100' },
  qualified: { bg: 'bg-purple-500', light: 'bg-purple-100' },
  converted: { bg: 'bg-green-500', light: 'bg-green-100' },
  lost: { bg: 'bg-gray-500', light: 'bg-gray-100' },
}

export default function LeadPipeline({ pipeline }) {
  const totalLeads = pipeline.reduce((sum, stage) => sum + stage.count, 0)

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">Sales Pipeline</h3>

      <div className="flex gap-4">
        {pipeline.map((stage, index) => {
          const colors = stageColors[stage.status] || stageColors.new
          const percentage = totalLeads > 0 ? (stage.count / totalLeads * 100).toFixed(1) : 0

          return (
            <div key={stage.status} className="flex-1">
              <div className={clsx('rounded-lg p-4', colors.light)}>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">{stage.label}</span>
                  <span className={clsx(
                    'px-2 py-0.5 rounded-full text-xs font-bold text-white',
                    colors.bg
                  )}>
                    {stage.count}
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={clsx('h-2 rounded-full', colors.bg)}
                    style={{ width: `${percentage}%` }}
                  />
                </div>
                <p className="text-xs text-gray-500 mt-1">{percentage}% of total</p>
              </div>

              {index < pipeline.length - 1 && (
                <div className="flex justify-center mt-2">
                  <svg className="w-4 h-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
                  </svg>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
