import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { leadsApi } from '../api/client'
import {
  MoreVertical,
  Edit2,
  Trash2,
  Star,
  Mail,
  Phone,
  Building
} from 'lucide-react'
import clsx from 'clsx'

const statusColors = {
  new: 'bg-blue-100 text-blue-800',
  contacted: 'bg-yellow-100 text-yellow-800',
  qualified: 'bg-purple-100 text-purple-800',
  converted: 'bg-green-100 text-green-800',
  lost: 'bg-gray-100 text-gray-800',
}

export default function LeadTable({ leads, onEdit }) {
  const [openMenu, setOpenMenu] = useState(null)
  const queryClient = useQueryClient()

  const deleteMutation = useMutation({
    mutationFn: (id) => leadsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['leads'])
    },
  })

  const scoreMutation = useMutation({
    mutationFn: (id) => leadsApi.score(id, true),
    onSuccess: () => {
      queryClient.invalidateQueries(['leads'])
    },
  })

  const handleDelete = (id) => {
    if (confirm('Are you sure you want to delete this lead?')) {
      deleteMutation.mutate(id)
    }
    setOpenMenu(null)
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Lead
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Contact
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Status
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Score
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Source
            </th>
            <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
              Actions
            </th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {leads.map((lead) => (
            <tr key={lead.id} className="hover:bg-gray-50">
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex items-center">
                  <div className="h-10 w-10 rounded-full bg-gray-200 flex items-center justify-center">
                    <span className="text-gray-600 font-medium">
                      {lead.name?.charAt(0)?.toUpperCase() || '?'}
                    </span>
                  </div>
                  <div className="ml-4">
                    <div className="text-sm font-medium text-gray-900">{lead.name}</div>
                    {lead.company && (
                      <div className="text-sm text-gray-500 flex items-center gap-1">
                        <Building className="h-3 w-3" />
                        {lead.company}
                      </div>
                    )}
                  </div>
                </div>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="text-sm text-gray-900 flex items-center gap-1">
                  <Mail className="h-3 w-3 text-gray-400" />
                  {lead.email}
                </div>
                {lead.phone && (
                  <div className="text-sm text-gray-500 flex items-center gap-1">
                    <Phone className="h-3 w-3 text-gray-400" />
                    {lead.phone}
                  </div>
                )}
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span className={clsx(
                  'px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full',
                  statusColors[lead.status] || statusColors.new
                )}>
                  {lead.status?.replace('_', ' ')}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex items-center gap-2">
                  <div className="w-16 bg-gray-200 rounded-full h-2">
                    <div
                      className={clsx(
                        'h-2 rounded-full',
                        lead.score >= 80 ? 'bg-green-500' :
                        lead.score >= 50 ? 'bg-yellow-500' : 'bg-red-500'
                      )}
                      style={{ width: `${lead.score}%` }}
                    />
                  </div>
                  <span className="text-sm text-gray-600">{lead.score}</span>
                </div>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                <span className={clsx(
                  'px-2 py-1 rounded text-xs',
                  lead.source === 'zoho' ? 'bg-red-100 text-red-700' :
                  lead.source === 'gohighlevel' ? 'bg-blue-100 text-blue-700' :
                  'bg-gray-100 text-gray-700'
                )}>
                  {lead.source}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                <div className="relative">
                  <button
                    onClick={() => setOpenMenu(openMenu === lead.id ? null : lead.id)}
                    className="p-1 rounded hover:bg-gray-100"
                  >
                    <MoreVertical className="h-5 w-5 text-gray-400" />
                  </button>
                  {openMenu === lead.id && (
                    <div className="absolute right-0 mt-2 w-48 rounded-md shadow-lg bg-white ring-1 ring-black ring-opacity-5 z-10">
                      <div className="py-1">
                        <button
                          onClick={() => { onEdit(lead); setOpenMenu(null) }}
                          className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 w-full text-left"
                        >
                          <Edit2 className="h-4 w-4" /> Edit
                        </button>
                        <button
                          onClick={() => { scoreMutation.mutate(lead.id); setOpenMenu(null) }}
                          className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 w-full text-left"
                        >
                          <Star className="h-4 w-4" /> Re-score
                        </button>
                        <button
                          onClick={() => handleDelete(lead.id)}
                          className="flex items-center gap-2 px-4 py-2 text-sm text-red-600 hover:bg-gray-100 w-full text-left"
                        >
                          <Trash2 className="h-4 w-4" /> Delete
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
