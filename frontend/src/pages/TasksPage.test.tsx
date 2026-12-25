import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../api/client'
import { fakeAuth, makeTask, renderPage, testSettings } from '../test/utils'
import TasksPage from './TasksPage'

describe('TasksPage', () => {
  it('shows an empty state', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    renderPage(<TasksPage />)
    expect(await screen.findByText('No tasks yet. Add your first one above.')).toBeInTheDocument()
  })

  it('creates a task with the default priority from Settings', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    const create = vi
      .spyOn(api, 'createTask')
      .mockResolvedValue(makeTask({ id: 'task-9', title: 'Book flights', priority: 'high' }))
    renderPage(<TasksPage />, { auth: fakeAuth({ settings: { ...testSettings, default_task_priority: 'high' } }) })

    const title = await screen.findByLabelText('New task')
    await userEvent.type(title, 'Book flights')
    await userEvent.click(screen.getByRole('button', { name: 'Add task' }))

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ title: 'Book flights', priority: 'high' }))
    expect(await screen.findByText('Book flights')).toBeInTheDocument()
    expect(title).toHaveValue('')
  })

  it('marks a task as done and filters', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([makeTask(), makeTask({ id: 'task-2', title: 'Call the bank' })])
    vi.spyOn(api, 'updateTask').mockImplementation(async (id, changes) => makeTask({ id, ...changes }))
    renderPage(<TasksPage />)

    const row = (await screen.findByText('Prepare board slides')).closest('.task-row') as HTMLElement
    await userEvent.selectOptions(within(row).getByRole('combobox'), 'done')
    expect(api.updateTask).toHaveBeenCalledWith('task-1', { status: 'done' })

    await userEvent.click(screen.getByRole('tab', { name: /Done/ }))
    expect(screen.getByText('Prepare board slides')).toBeInTheDocument()
    expect(screen.queryByText('Call the bank')).not.toBeInTheDocument()
  })

  it('deletes a task after confirmation', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([makeTask()])
    const remove = vi.spyOn(api, 'deleteTask').mockResolvedValue(undefined)
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    renderPage(<TasksPage />)

    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))
    expect(remove).toHaveBeenCalledWith('task-1')
    expect(await screen.findByText('No tasks yet. Add your first one above.')).toBeInTheDocument()
  })

  it('edits a task', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([makeTask()])
    vi.spyOn(api, 'updateTask').mockImplementation(async (id, changes) => makeTask({ id, ...changes }))
    renderPage(<TasksPage />)

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    const title = screen.getByDisplayValue('Prepare board slides')
    await userEvent.clear(title)
    await userEvent.type(title, 'Prepare final slides')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText('Prepare final slides')).toBeInTheDocument()
  })

  it('shows an API failure', async () => {
    vi.spyOn(api, 'listTasks').mockRejectedValue(new ApiError(0, 'network_error', "Can't reach the server."))
    renderPage(<TasksPage />)
    expect(await screen.findByText("Can't reach the server.")).toBeInTheDocument()
  })

  it('keeps text typed while the previous task is still saving', async () => {
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    let finish: (task: ReturnType<typeof makeTask>) => void = () => {}
    vi.spyOn(api, 'createTask').mockImplementation(() => new Promise((resolve) => (finish = resolve)))
    renderPage(<TasksPage />)

    const title = await screen.findByLabelText('New task')
    await userEvent.type(title, 'First task')
    await userEvent.click(screen.getByRole('button', { name: 'Add task' }))
    await userEvent.clear(title)
    await userEvent.type(title, 'Second task')
    finish(makeTask({ id: 'task-7', title: 'First task' }))

    expect(await screen.findByText('First task')).toBeInTheDocument()
    expect(title).toHaveValue('Second task')
  })
})
