'use client'

import { useQuery } from '@tanstack/react-query'
import { analyticsApi, workflowsApi } from '@/lib/api'
import { useAuthStore } from '@/lib/store'
import {
  BoltIcon,
  PlayIcon,
  CheckCircleIcon,
  XCircleIcon,
  CpuChipIcon,
  CurrencyDollarIcon,
} from '@heroicons/react/24/outline'
import Link from 'next/link'

export default function DashboardPage() {
  const { currentOrganization } = useAuthStore()
  const orgId = currentOrganization?.id

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats', orgId],
    queryFn: () => analyticsApi.getDashboard(orgId!, 30),
    enabled: !!orgId,
  })

  const { data: workflows, isLoading: workflowsLoading } = useQuery({
    queryKey: ['workflows', orgId],
    queryFn: () => workflowsApi.list(orgId!),
    enabled: !!orgId,
  })

  const dashboardStats = stats?.data
  const recentWorkflows = workflows?.data?.slice(0, 5)

  const statCards = [
    {
      name: 'Total Workflows',
      value: dashboardStats?.total_workflows || 0,
      icon: BoltIcon,
      color: 'bg-blue-500',
    },
    {
      name: 'Total Runs',
      value: dashboardStats?.total_runs || 0,
      icon: PlayIcon,
      color: 'bg-purple-500',
    },
    {
      name: 'Success Rate',
      value: `${dashboardStats?.success_rate || 0}%`,
      icon: CheckCircleIcon,
      color: 'bg-green-500',
    },
    {
      name: 'AI Tokens Used',
      value: (dashboardStats?.total_tokens_used || 0).toLocaleString(),
      icon: CpuChipIcon,
      color: 'bg-orange-500',
    },
    {
      name: 'API Calls',
      value: (dashboardStats?.total_api_calls || 0).toLocaleString(),
      icon: PlayIcon,
      color: 'bg-cyan-500',
    },
    {
      name: 'Est. Cost',
      value: `$${(dashboardStats?.estimated_cost || 0).toFixed(2)}`,
      icon: CurrencyDollarIcon,
      color: 'bg-pink-500',
    },
  ]

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600">Overview of your workflow automation</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
        {statCards.map((stat) => (
          <div key={stat.name} className="card">
            <div className="flex items-center">
              <div className={`p-3 rounded-lg ${stat.color}`}>
                <stat.icon className="h-6 w-6 text-white" />
              </div>
              <div className="ml-4">
                <p className="text-sm text-gray-500">{stat.name}</p>
                <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Workflows */}
      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900">Recent Workflows</h2>
          <Link href="/dashboard/workflows" className="text-primary-600 hover:text-primary-700 text-sm font-medium">
            View all
          </Link>
        </div>
        
        {workflowsLoading ? (
          <div className="text-center py-8 text-gray-500">Loading...</div>
        ) : recentWorkflows?.length > 0 ? (
          <div className="space-y-4">
            {recentWorkflows.map((workflow: any) => (
              <div key={workflow.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center">
                  <BoltIcon className="h-8 w-8 text-primary-600 mr-3" />
                  <div>
                    <p className="font-medium text-gray-900">{workflow.name}</p>
                    <p className="text-sm text-gray-500">
                      {workflow.run_count} runs • {workflow.success_count} successful
                    </p>
                  </div>
                </div>
                <div className="flex items-center space-x-2">
                  <span
                    className={`px-2 py-1 text-xs font-medium rounded-full ${
                      workflow.status === 'active'
                        ? 'bg-green-100 text-green-700'
                        : workflow.status === 'draft'
                        ? 'bg-gray-100 text-gray-700'
                        : 'bg-yellow-100 text-yellow-700'
                    }`}
                  >
                    {workflow.status}
                  </span>
                  <Link
                    href={`/dashboard/workflows/${workflow.id}`}
                    className="text-primary-600 hover:text-primary-700 text-sm font-medium"
                  >
                    View
                  </Link>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <BoltIcon className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500 mb-4">No workflows yet</p>
            <Link href="/dashboard/workflows/new" className="btn-primary">
              Create your first workflow
            </Link>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
        <Link href="/dashboard/workflows/new" className="card hover:shadow-lg transition-shadow group">
          <div className="text-center">
            <div className="w-12 h-12 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-4 group-hover:bg-primary-200 transition-colors">
              <BoltIcon className="h-6 w-6 text-primary-600" />
            </div>
            <h3 className="font-semibold text-gray-900 mb-1">Create Workflow</h3>
            <p className="text-sm text-gray-500">Build a new automation workflow</p>
          </div>
        </Link>

        <Link href="/dashboard/integrations" className="card hover:shadow-lg transition-shadow group">
          <div className="text-center">
            <div className="w-12 h-12 rounded-full bg-purple-100 flex items-center justify-center mx-auto mb-4 group-hover:bg-purple-200 transition-colors">
              <CpuChipIcon className="h-6 w-6 text-purple-600" />
            </div>
            <h3 className="font-semibold text-gray-900 mb-1">Add Integration</h3>
            <p className="text-sm text-gray-500">Connect external services</p>
          </div>
        </Link>

        <Link href="/dashboard/analytics" className="card hover:shadow-lg transition-shadow group">
          <div className="text-center">
            <div className="w-12 h-12 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4 group-hover:bg-green-200 transition-colors">
              <CheckCircleIcon className="h-6 w-6 text-green-600" />
            </div>
            <h3 className="font-semibold text-gray-900 mb-1">View Analytics</h3>
            <p className="text-sm text-gray-500">Monitor performance metrics</p>
          </div>
        </Link>
      </div>
    </div>
  )
}
