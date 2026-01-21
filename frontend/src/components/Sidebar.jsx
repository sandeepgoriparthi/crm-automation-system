import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  Workflow,
  RefreshCw,
  Zap
} from 'lucide-react'
import clsx from 'clsx'

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'Leads', href: '/leads', icon: Users },
  { name: 'Workflows', href: '/workflows', icon: Workflow },
  { name: 'Sync Logs', href: '/sync', icon: RefreshCw },
]

export default function Sidebar() {
  return (
    <div className="w-64 bg-gray-900 text-white flex flex-col">
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <Zap className="h-8 w-8 text-blue-400" />
          <div>
            <h1 className="font-bold text-lg">CRM Automation</h1>
            <p className="text-xs text-gray-400">Multi-Platform Sync</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-1">
        {navigation.map((item) => (
          <NavLink
            key={item.name}
            to={item.href}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-300 hover:bg-gray-800 hover:text-white'
              )
            }
          >
            <item.icon className="h-5 w-5" />
            {item.name}
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-gray-800">
        <div className="bg-gray-800 rounded-lg p-3">
          <p className="text-xs text-gray-400 mb-1">Connected Platforms</p>
          <div className="flex gap-2">
            <span className="px-2 py-1 bg-red-600/20 text-red-400 rounded text-xs">Zoho</span>
            <span className="px-2 py-1 bg-blue-600/20 text-blue-400 rounded text-xs">GHL</span>
          </div>
        </div>
      </div>
    </div>
  )
}
