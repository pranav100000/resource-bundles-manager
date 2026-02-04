'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Link from 'next/link'
import { workflowsApi } from '@/lib/api'
import { useAuthStore } from '@/lib/store'
import toast from 'react-hot-toast'
import {
  PlusIcon,
  BoltIcon,
  PlayIcon,
  TrashIcon,
  MagnifyingGlassIcon,
} from '@heroicons/react/24/outline'

export default function WorkflowsPage() {
  const { currentOrganization } = useAuthStore()
  const orgId = currentOrganization?.id
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')

  const { data: workflows, isLoading } = useQuery({
    queryKey: ['workflows', orgId, search, statusFilter],
    queryFn: () => workflowsApi.list(orgId!, { search, status: statusFilter || undefined }),
    enabled: !!orgId,
  })

  const deleteMutation = useMutation({
    mutationFn: (workflowId: string) => workflowsApi.delete(orgId!, workflowId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
      toast.success('Workflow deleted')
    },
    onError: () => {
      toast.error('Failed to delete workflow')
    },
  })

  const runMutation = useMutation({
    mutationFn: (workflowId: string) => workflowsApi.run(orgId!, workflowId),
    onSuccess: () => {
      toast.success('Workflow started')
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
    onError: () => {
      toast.error('Failed to run workflow')
    },
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Workflows</h1>
          <p className="text-gray-600">Create and manage your automation workflows</p>
        </div>
        <Link href="/dashboard/workflows/new" className="btn-primary inline-flex items-center">
          <PlusIcon className="h-5 w-5 mr-2" />
          New Workflow
        </Link>
      </div>

      {/* Filters */}
      <div className="card mb-6">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1 relative">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search workflows..."
              className="input pl-10"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="input w-full md:w-48"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="paused">Paused</option>
            <option value="archived">Archived</option>
          </select>
        </div>
      </div>

      {/* Workflows List */}
      {isLoading ? (
        <div className="card text-center py-12">
          <div className="animate-spin h-8 w-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
          <p className="mt-4 text-gray-500">Loading workflows...</p>
        </div>
      ) : workflows?.data?.length > 0 ? (
        <div className="grid gap-4">
          {workflows.data.map((workflow: any) => (
            <div key={workflow.id} className="card hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between">
                <div className="flex items-center">
                  <div className="p-3 bg-primary-100 rounded-lg mr-4">
                    <BoltIcon className="h-6 w-6 text-primary-600" />
                  </div>
                  <div>
                    <Link
                      href={`/dashboard/workflows/${workflow.id}`}
                      className="font-semibold text-gray-900 hover:text-primary-600"
                    >
                      {workflow.name}
                    </Link>
                    <p className="text-sm text-gray-500">{workflow.description || 'No description'}</p>
                    <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
                      <span>Trigger: {workflow.trigger_type}</span>
                      <span>•</span>
                      <span>{workflow.run_count} runs</span>
                      <span>•</span>
                      <span>{workflow.success_count} successful</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span
                    className={`px-3 py-1 text-xs font-medium rounded-full ${
                      workflow.status === 'active'
                        ? 'bg-green-100 text-green-700'
                        : workflow.status === 'draft'
                        ? 'bg-gray-100 text-gray-700'
                        : workflow.status === 'paused'
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-red-100 text-red-700'
                    }`}
                  >
                    {workflow.status}
                  </span>

                  <button
                    onClick={() => runMutation.mutate(workflow.id)}
                    disabled={runMutation.isPending}
                    className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                    title="Run workflow"
                  >
                    <PlayIcon className="h-5 w-5" />
                  </button>

                  <button
                    onClick={() => {
                      if (confirm('Are you sure you want to delete this workflow?')) {
                        deleteMutation.mutate(workflow.id)
                      }
                    }}
                    disabled={deleteMutation.isPending}
                    className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                    title="Delete workflow"
                  >
                    <TrashIcon className="h-5 w-5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card text-center py-12">
          <BoltIcon className="h-12 w-12 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No workflows found</h3>
          <p className="text-gray-500 mb-6">
            {search || statusFilter
              ? 'Try adjusting your search or filters'
              : 'Get started by creating your first workflow'}
          </p>
          {!search && !statusFilter && (
            <Link href="/dashboard/workflows/new" className="btn-primary inline-flex items-center">
              <PlusIcon className="h-5 w-5 mr-2" />
              Create Workflow
            </Link>
          )}
        </div>
      )}
    </div>
  )
}
