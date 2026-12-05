import { type FormEvent, useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Check,
  CircleHelp,
  LogOut,
  Network,
  Plus,
  RefreshCw,
  Router,
  Search,
  Server,
  Wifi,
  X,
} from 'lucide-react'
import { useAuth } from './auth/AuthContext.tsx'
import './Dashboard.css'

type Device = {
  device_id: number | string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type DeviceRegistration = {
  name: string
  device_type: Device['device_type']
  ip_address: string
  status: Device['status']
}

type DeviceTypeAnalytics = {
  device_type: Device['device_type']
  online_count: number
  offline_count: number
  total_count: number
}

type DeviceAlertCount = {
  device_id: number
  device_name: string
  alert_count: number
}

type LatestAlert = {
  alert_id: number
  device_id: number
  device_name: string | null
  message: string
  timestamp: string
}

type DeviceAnalytics = {
  total_devices: number
  online_count: number
  offline_count: number
  device_type_counts: DeviceTypeAnalytics[]
  total_alerts: number
  alert_counts_by_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

type LoadState = 'loading' | 'ready' | 'empty' | 'error'
type ResultState = 'loading' | 'ready' | 'empty' | 'error'
type AnalyticsState = 'loading' | 'ready' | 'error'

const IPV4_PATTERN = String.raw`^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$`

function formatAlertTimestamp(timestamp: string) {
  const parsed = new Date(timestamp)
  if (Number.isNaN(parsed.getTime())) return timestamp
  return parsed.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

function registrationErrorMessage(payload: unknown, status: number) {
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = (payload as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail.flatMap((issue) => {
        if (typeof issue !== 'object' || issue === null || !('msg' in issue)) return []
        const message = (issue as { msg?: unknown }).msg
        if (typeof message !== 'string') return []
        const location = 'loc' in issue ? (issue as { loc?: unknown }).loc : undefined
        const field = Array.isArray(location) ? location[location.length - 1] : undefined
        const label = field === 'device_type'
          ? 'Device type'
          : field === 'ip_address'
            ? 'IP address'
            : field === 'name'
              ? 'Name'
              : undefined
        return [label ? `${label}: ${message}` : message]
      })
      if (messages.length > 0) return messages.join(' ')
    }
  }
  return `Registration failed (HTTP ${status}).`
}

function apiResponseErrorMessage(status: number) {
  if (status === 403) return 'Your account does not have permission to view this information.'
  return `The API returned HTTP ${status}.`
}

function TypeIcon({ type }: { type: string }) {
  if (type === 'router') return <Router aria-hidden="true" size={17} />
  if (type === 'switch') return <Network aria-hidden="true" size={17} />
  if (type === 'server') return <Server aria-hidden="true" size={17} />
  return <CircleHelp aria-hidden="true" size={17} />
}

export default function Dashboard() {
  const { profile, logout, request } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const [devices, setDevices] = useState<Device[]>([])
  const [visibleDevices, setVisibleDevices] = useState<Device[]>([])
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [resultState, setResultState] = useState<ResultState>('loading')
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsState, setAnalyticsState] = useState<AnalyticsState>('loading')
  const [analyticsError, setAnalyticsError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [refreshing, setRefreshing] = useState(false)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [resultError, setResultError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | Device['status']>('all')
  const [deviceTypeFilter, setDeviceTypeFilter] = useState<'all' | Device['device_type']>('all')
  const [registrationOpen, setRegistrationOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [registrationError, setRegistrationError] = useState('')
  const [registrationSuccess, setRegistrationSuccess] = useState('')
  const [statusActionError, setStatusActionError] = useState('')
  const [statusActionSuccess, setStatusActionSuccess] = useState('')
  const [statusUpdatingId, setStatusUpdatingId] = useState<Device['device_id'] | null>(null)
  const registrationFormRef = useRef<HTMLFormElement>(null)
  const nameInputRef = useRef<HTMLInputElement>(null)
  const addDeviceButtonRef = useRef<HTMLButtonElement>(null)
  const registrationWasOpen = useRef(false)
  const mutationControllerRef = useRef<AbortController | null>(null)

  useEffect(() => () => mutationControllerRef.current?.abort(), [])

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      try {
        const response = await request('/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(apiResponseErrorMessage(response.status))
        const payload: unknown = await response.json()
        if (!Array.isArray(payload)) throw new Error('The API response was not a device list.')

        const records = payload as Device[]
        setDevices(records)
        setLoadState(records.length === 0 ? 'empty' : 'ready')
        setUpdatedAt(new Date())
        setErrorMessage('')
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return
        setLoadState('error')
        setErrorMessage(error instanceof Error ? error.message : 'Could not load devices.')
      } finally {
        if (!controller.signal.aborted) setRefreshing(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshKey, request])

  useEffect(() => {
    const controller = new AbortController()

    async function loadFilteredDevices() {
      setResultState('loading')
      const params = new URLSearchParams()
      const searchTerm = search.trim()
      if (searchTerm) params.set('search', searchTerm)
      if (statusFilter !== 'all') params.set('status', statusFilter)
      if (deviceTypeFilter !== 'all') params.set('device_type', deviceTypeFilter)

      try {
        const query = params.toString()
        const response = await request(`/devices${query ? `?${query}` : ''}`, {
          signal: controller.signal,
        })
        if (!response.ok) throw new Error(apiResponseErrorMessage(response.status))
        const payload: unknown = await response.json()
        if (!Array.isArray(payload)) throw new Error('The API response was not a device list.')

        const records = payload as Device[]
        setVisibleDevices(records)
        setResultState(records.length === 0 ? 'empty' : 'ready')
        setResultError('')
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return
        setResultState('error')
        setResultError(error instanceof Error ? error.message : 'Could not load matching devices.')
      }
    }

    void loadFilteredDevices()
    return () => controller.abort()
  }, [search, statusFilter, deviceTypeFilter, refreshKey, request])

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      setAnalyticsState('loading')
      try {
        const response = await request('/analytics/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(apiResponseErrorMessage(response.status))
        const payload: unknown = await response.json()
        if (typeof payload !== 'object' || payload === null) {
          throw new Error('The API response was not a device analytics object.')
        }

        setAnalytics(payload as DeviceAnalytics)
        setAnalyticsState('ready')
        setAnalyticsError('')
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return
        setAnalyticsState('error')
        setAnalyticsError(error instanceof Error ? error.message : 'Could not load device analytics.')
      }
    }

    void loadAnalytics()
    return () => controller.abort()
  }, [refreshKey, request])

  useEffect(() => {
    if (registrationOpen) {
      registrationWasOpen.current = true
      nameInputRef.current?.focus()
    } else if (registrationWasOpen.current) {
      registrationWasOpen.current = false
      addDeviceButtonRef.current?.focus()
    }
  }, [registrationOpen])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length
  const hasActiveFilters = Boolean(search.trim())
    || statusFilter !== 'all'
    || deviceTypeFilter !== 'all'
  const connectionLabel = loadState === 'error'
    ? 'API unavailable'
    : loadState === 'loading'
      ? 'Connecting to API'
      : 'API connected'

  function refreshInventory() {
    setRefreshing(true)
    if (devices.length === 0) setLoadState('loading')
    setRefreshKey((key) => key + 1)
  }

  function clearFilters() {
    setSearch('')
    setStatusFilter('all')
    setDeviceTypeFilter('all')
  }

  function openRegistration() {
    setRegistrationError('')
    setRegistrationSuccess('')
    setRegistrationOpen(true)
  }

  function closeRegistration() {
    if (submitting) return
    setRegistrationOpen(false)
    setRegistrationError('')
  }

  async function updateDeviceStatus(device: Device) {
    mutationControllerRef.current?.abort()
    const controller = new AbortController()
    mutationControllerRef.current = controller
    setStatusUpdatingId(device.device_id)
    setStatusActionError('')
    setStatusActionSuccess('')

    const nextStatus = device.status === 'online' ? 'offline' : 'online'
    try {
      const response = await request(`/devices/${encodeURIComponent(String(device.device_id))}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: nextStatus }),
        signal: controller.signal,
      })

      if (controller.signal.aborted) return
      if (!response.ok) {
        if (response.status === 401) return
        const errorPayload: unknown = await response.json().catch(() => null)
        setStatusActionError(response.status === 403
          ? 'Your account does not have permission to change device status.'
          : registrationErrorMessage(errorPayload, response.status))
        return
      }

      const updated = await response.json() as Device
      setStatusActionSuccess(`${updated.name} is now ${updated.status}.`)
      refreshInventory()
    } catch (error) {
      if (controller.signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) return
      setStatusActionError('Could not reach the NetPulse API. Check the connection and try again.')
    } finally {
      if (mutationControllerRef.current === controller) mutationControllerRef.current = null
      if (!controller.signal.aborted) setStatusUpdatingId(null)
    }
  }

  async function registerDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    const name = String(formData.get('name') ?? '').trim()
    if (!name) {
      setRegistrationError('Enter a device name.')
      return
    }

    const payload: DeviceRegistration = {
      name,
      device_type: String(formData.get('device_type')) as Device['device_type'],
      ip_address: String(formData.get('ip_address') ?? '').trim(),
      status: String(formData.get('status')) as Device['status'],
    }
    setSubmitting(true)
    setRegistrationError('')
    mutationControllerRef.current?.abort()
    const controller = new AbortController()
    mutationControllerRef.current = controller

    try {
      const response = await request('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal,
      })

      if (controller.signal.aborted) return
      if (!response.ok) {
        if (response.status === 401) return
        const errorPayload: unknown = await response.json().catch(() => null)
        setRegistrationError(registrationErrorMessage(errorPayload, response.status))
        return
      }

      const registered = await response.json() as Device
      setRegistrationSuccess(`${registered.name} was added to the inventory.`)
      registrationFormRef.current?.reset()
      setRegistrationOpen(false)
      refreshInventory()
    } catch (error) {
      if (controller.signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) return
      setRegistrationError('Could not reach the NetPulse API. Check the connection and try again.')
    } finally {
      if (mutationControllerRef.current === controller) mutationControllerRef.current = null
      if (!controller.signal.aborted) setSubmitting(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#inventory" aria-label="NetPulse home">
          <span className="brand-mark"><Activity aria-hidden="true" size={19} /></span>
          <span className="brand-name">NetPulse</span>
        </a>
        <div className="topbar-right">
          <span className={`connection ${loadState === 'error' ? 'connection-error' : ''}`}>
            <span className="connection-dot" />{connectionLabel}
          </span>
          <span className="topbar-divider" aria-hidden="true" />
          <span className="workspace-label">NETWORK OPERATIONS</span>
          <div className="topbar-user">
            <span className="topbar-identity">
              <strong>{profile?.username}</strong>
              <span>{profile?.role}</span>
            </span>
            <button
              className="logout-button"
              type="button"
              onClick={logout}
              aria-label="Log out"
              title="Log out"
            >
              <LogOut aria-hidden="true" size={16} />
              <span>Log out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="dashboard" id="inventory">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow"><span /> LIVE INVENTORY</p>
            <h1 id="page-title">Device inventory</h1>
            <p className="page-description">A current view of registered network equipment.</p>
          </div>
          <div className="heading-actions">
            <div className="sync-copy" aria-live="polite">
              <span className="sync-label">LAST SYNC</span>
              <span className="sync-time">
                {updatedAt ? updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Waiting'}
              </span>
            </div>
            <div className="heading-buttons">
              {isAdmin && (
                <button
                  ref={addDeviceButtonRef}
                  className="add-device-button"
                  type="button"
                  onClick={openRegistration}
                >
                  <Plus aria-hidden="true" size={16} />
                  <span>Add Device</span>
                </button>
              )}
              <button
                className="refresh-button"
                type="button"
                onClick={refreshInventory}
                disabled={refreshing || loadState === 'loading'}
                aria-label="Refresh device inventory"
                title="Refresh inventory"
              >
                <RefreshCw aria-hidden="true" size={16} className={refreshing ? 'spinning' : ''} />
                <span>Refresh</span>
              </button>
            </div>
          </div>
        </section>

        {registrationSuccess && (
          <p className="registration-success" role="status">
            <Check aria-hidden="true" size={17} />{registrationSuccess}
          </p>
        )}
        {statusActionSuccess && (
          <p className="registration-success" role="status">
            <Check aria-hidden="true" size={17} />{statusActionSuccess}
          </p>
        )}
        {statusActionError && (
          <p className="registration-error status-action-message" role="alert">
            <AlertTriangle aria-hidden="true" size={17} />{statusActionError}
          </p>
        )}

        <section className="metrics" aria-label="Device summary">
          <article className="metric-card metric-total">
            <div className="metric-topline">
              <span className="metric-label">TOTAL DEVICES</span>
              <span className="metric-icon"><Network aria-hidden="true" size={18} /></span>
            </div>
            <p className="metric-value">{loadState === 'loading' ? '—' : devices.length}</p>
            <p className="metric-note">Registered in inventory</p>
          </article>
          <article className="metric-card">
            <div className="metric-topline">
              <span className="metric-label">ONLINE</span>
              <span className="metric-icon metric-icon-online"><Check aria-hidden="true" size={18} /></span>
            </div>
            <p className="metric-value">{loadState === 'loading' ? '—' : onlineCount}</p>
            <p className="metric-note">Reporting as available</p>
          </article>
          <article className="metric-card">
            <div className="metric-topline">
              <span className="metric-label">OFFLINE</span>
              <span className="metric-icon metric-icon-offline"><X aria-hidden="true" size={18} /></span>
            </div>
            <p className="metric-value">{loadState === 'loading' ? '—' : offlineCount}</p>
            <p className="metric-note">Currently unavailable</p>
          </article>
        </section>

        {analyticsState === 'loading' && (
          <div className="analytics-state" role="status" aria-live="polite">
            Loading device analytics...
          </div>
        )}
        {analyticsState === 'error' && (
          <div className="analytics-state analytics-state-error" role="alert">
            <span>{analyticsError || 'Could not load device analytics.'}</span>
            <button className="state-action" type="button" onClick={refreshInventory}>
              <RefreshCw aria-hidden="true" size={15} /> Try again
            </button>
          </div>
        )}
        {analyticsState === 'ready' && analytics && (
          <section className="analytics-grid" aria-label="Device and alert analytics">
            <article className="analytics-panel" aria-labelledby="device-analytics-title">
              <div className="analytics-heading">
                <div>
                  <p className="eyebrow"><span /> DISTRIBUTION</p>
                  <h2 id="device-analytics-title">Device analytics</h2>
                </div>
                <span className="record-count">{analytics.total_devices} devices</span>
              </div>
              <div className="device-distribution">
                {analytics.device_type_counts.map((group) => {
                  const onlineWidth = group.total_count > 0
                    ? (group.online_count / group.total_count) * 100
                    : 0
                  const offlineWidth = group.total_count > 0
                    ? (group.offline_count / group.total_count) * 100
                    : 0

                  return (
                    <div className="distribution-row" key={group.device_type}>
                      <div className="distribution-topline">
                        <span className="distribution-name">{group.device_type}</span>
                        <span className="distribution-total">{group.total_count} total</span>
                      </div>
                      <div
                        className="distribution-bar"
                        role="img"
                        aria-label={`${group.device_type}: ${group.online_count} online, ${group.offline_count} offline`}
                      >
                        {onlineWidth > 0 && <span className="distribution-online" style={{ width: `${onlineWidth}%` }} />}
                        {offlineWidth > 0 && <span className="distribution-offline" style={{ width: `${offlineWidth}%` }} />}
                      </div>
                      <div className="distribution-legend">
                        <span><i className="legend-dot legend-dot-online" />Online {group.online_count}</span>
                        <span><i className="legend-dot legend-dot-offline" />Offline {group.offline_count}</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            </article>

            <article className="analytics-panel" aria-labelledby="alert-analytics-title">
              <div className="analytics-heading">
                <div>
                  <p className="eyebrow"><span /> OPERATIONS SIGNALS</p>
                  <h2 id="alert-analytics-title">Alert analytics</h2>
                </div>
              </div>
              <div className="alert-metrics">
                <div>
                  <span className="alert-metric-label">TOTAL ALERTS</span>
                  <strong>{analytics.total_alerts}</strong>
                </div>
                <div>
                  <span className="alert-metric-label">REPEATED-ALERT DEVICES</span>
                  <strong>{analytics.repeated_alert_devices.length}</strong>
                </div>
              </div>

              <section className="analytics-subsection" aria-labelledby="repeated-alerts-title">
                <h3 id="repeated-alerts-title">Repeated alerts</h3>
                {analytics.repeated_alert_devices.length === 0 ? (
                  <p className="analytics-empty">No devices have repeated alerts.</p>
                ) : (
                  <div className="analytics-table-scroll">
                    <table className="analytics-table">
                      <thead>
                        <tr><th scope="col">DEVICE</th><th scope="col">ALERTS</th></tr>
                      </thead>
                      <tbody>
                        {analytics.repeated_alert_devices.map((device) => (
                          <tr key={device.device_id}>
                            <td>{device.device_name}</td>
                            <td className="analytics-count-cell">{device.alert_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>

              <section className="analytics-subsection" aria-labelledby="latest-alerts-title">
                <h3 id="latest-alerts-title">Latest alerts</h3>
                {analytics.latest_alerts.length === 0 ? (
                  <p className="analytics-empty">No alerts recorded.</p>
                ) : (
                  <ol className="latest-alerts">
                    {analytics.latest_alerts.slice(0, 5).map((alert) => (
                      <li key={alert.alert_id}>
                        <span className="latest-alert-icon"><AlertTriangle aria-hidden="true" size={15} /></span>
                        <span className="latest-alert-copy">
                          <strong>{alert.device_name ?? `Device ${alert.device_id}`}</strong>
                          <span>{alert.message}</span>
                        </span>
                        <time dateTime={alert.timestamp}>{formatAlertTimestamp(alert.timestamp)}</time>
                      </li>
                    ))}
                  </ol>
                )}
              </section>
            </article>
          </section>
        )}

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="section-heading">
            <div>
              <h2 id="inventory-title">All devices</h2>
              <p>Inventory records from the NetPulse API</p>
            </div>
            <span className="record-count" aria-live="polite">
              {resultState === 'ready' ? `${visibleDevices.length} records` : resultState === 'empty' ? '0 records' : ' '}
            </span>
          </div>

          <div className="inventory-toolbar" role="group" aria-label="Search and filter devices">
            <label className="search-control">
              <Search aria-hidden="true" size={16} />
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search name or IP address"
                aria-label="Search by device name or IP address"
              />
            </label>
            <label className="filter-control">
              <span>Status</span>
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as typeof statusFilter)}
                aria-label="Filter by status"
              >
                <option value="all">All</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-control">
              <span>Device type</span>
              <select
                value={deviceTypeFilter}
                onChange={(event) => setDeviceTypeFilter(event.target.value as typeof deviceTypeFilter)}
                aria-label="Filter by device type"
              >
                <option value="all">All</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button
              className="clear-filters"
              type="button"
              onClick={clearFilters}
              disabled={!hasActiveFilters}
            >
              <X aria-hidden="true" size={15} />
              Clear filters
            </button>
          </div>

          {(loadState === 'loading' || (loadState === 'ready' && resultState === 'loading')) && <LoadingTable />}
          {loadState === 'error' && (
            <div className="state-panel" role="alert">
              <span className="state-icon state-icon-error"><AlertTriangle aria-hidden="true" size={21} /></span>
              <h3>Could not load devices</h3>
              <p>{errorMessage || 'Check that the API is running, then try again.'}</p>
              <button className="state-action" type="button" onClick={refreshInventory}>
                <RefreshCw aria-hidden="true" size={15} /> Try again
              </button>
            </div>
          )}
          {loadState === 'empty' && (
            <div className="state-panel">
              <span className="state-icon"><Wifi aria-hidden="true" size={21} /></span>
              <h3>No devices registered</h3>
              <p>Devices will appear here when they are added to the inventory.</p>
            </div>
          )}
          {loadState === 'ready' && resultState === 'error' && (
            <div className="state-panel" role="alert">
              <span className="state-icon state-icon-error"><AlertTriangle aria-hidden="true" size={21} /></span>
              <h3>Could not load matching devices</h3>
              <p>{resultError || 'Check that the API is running, then try again.'}</p>
              <button className="state-action" type="button" onClick={refreshInventory}>
                <RefreshCw aria-hidden="true" size={15} /> Try again
              </button>
            </div>
          )}
          {loadState === 'ready' && resultState === 'empty' && (
            <div className="state-panel">
              <span className="state-icon"><Search aria-hidden="true" size={21} /></span>
              <h3>No matching devices</h3>
              <p>Try a different search or clear the selected filters.</p>
            </div>
          )}
          {loadState === 'ready' && resultState === 'ready' && (
            <div className="table-scroll">
              <table className="device-table">
                <thead>
                  <tr>
                    <th scope="col">ID</th><th scope="col">DEVICE</th><th scope="col">TYPE</th><th scope="col">IP ADDRESS</th><th scope="col">STATUS</th>
                    {isAdmin && <th scope="col">ACTION</th>}
                  </tr>
                </thead>
                <tbody>
                  {visibleDevices.map((device) => (
                    <tr key={String(device.device_id)}>
                      <td className="id-cell">{device.device_id}</td>
                      <td className="name-cell">{device.name}</td>
                      <td>
                        <span className="type-cell">
                          <span className="type-icon"><TypeIcon type={device.device_type} /></span>
                          <span>{device.device_type}</span>
                        </span>
                      </td>
                      <td className="ip-cell">{device.ip_address}</td>
                      <td>
                        <span className={`status-badge ${device.status === 'online' ? 'status-online' : 'status-offline'}`}>
                          <span className="status-dot" />{device.status}
                        </span>
                      </td>
                      {isAdmin && (
                        <td className="status-action-cell">
                          <button
                            className="update-status-button"
                            type="button"
                            onClick={() => updateDeviceStatus(device)}
                            disabled={statusUpdatingId === device.device_id}
                            aria-label={`Mark ${device.name} ${device.status === 'online' ? 'offline' : 'online'}`}
                          >
                            {statusUpdatingId === device.device_id
                              ? 'Updating…'
                              : `Mark ${device.status === 'online' ? 'offline' : 'online'}`}
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <footer className="page-footer">
          <span><span className="footer-pulse" /> INVENTORY SERVICE</span>
          <span>{devices.length} {devices.length === 1 ? 'device' : 'devices'} tracked</span>
        </footer>
      </main>

      {registrationOpen && (
        <div
          className="registration-backdrop"
          onClick={(event) => {
            if (event.target === event.currentTarget) closeRegistration()
          }}
        >
          <section
            className="registration-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="registration-title"
            onKeyDown={(event) => {
              if (event.key === 'Escape') closeRegistration()
            }}
          >
            <div className="dialog-heading">
              <div>
                <p className="eyebrow"><span /> DEVICE REGISTRATION</p>
                <h2 id="registration-title">Add a device</h2>
              </div>
              <button
                className="dialog-close"
                type="button"
                onClick={closeRegistration}
                disabled={submitting}
                aria-label="Close registration form"
                title="Close"
              >
                <X aria-hidden="true" size={18} />
              </button>
            </div>
            <p className="dialog-description">Enter the device details to add it to inventory.</p>

            {registrationError && (
              <div className="registration-error" role="alert">
                <AlertTriangle aria-hidden="true" size={17} />
                <span>{registrationError}</span>
              </div>
            )}

            <form ref={registrationFormRef} className="registration-form" onSubmit={registerDevice}>
              <label className="form-field">
                <span>Device name <b aria-hidden="true">*</b></span>
                <input
                  ref={nameInputRef}
                  name="name"
                  type="text"
                  minLength={1}
                  maxLength={100}
                  autoComplete="off"
                  placeholder="e.g. Core router"
                  required
                />
              </label>
              <label className="form-field">
                <span>Device type <b aria-hidden="true">*</b></span>
                <select name="device_type" defaultValue="" required>
                  <option value="" disabled>Select a device type</option>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              <label className="form-field">
                <span>IPv4 address <b aria-hidden="true">*</b></span>
                <input
                  name="ip_address"
                  type="text"
                  inputMode="decimal"
                  autoComplete="off"
                  maxLength={15}
                  pattern={IPV4_PATTERN}
                  title="Enter a valid IPv4 address, such as 192.168.1.1"
                  placeholder="192.168.1.1"
                  required
                />
              </label>
              <label className="form-field">
                <span>Initial status</span>
                <select name="status" defaultValue="online">
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </label>
              <div className="dialog-actions">
                <button
                  className="cancel-button"
                  type="button"
                  onClick={closeRegistration}
                  disabled={submitting}
                >
                  Cancel
                </button>
                <button className="submit-button" type="submit" disabled={submitting}>
                  {submitting && <RefreshCw aria-hidden="true" size={15} className="spinning" />}
                  {submitting ? 'Registering...' : 'Register device'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}

function LoadingTable() {
  return (
    <div className="loading-state" aria-label="Loading devices" aria-busy="true">
      <div className="loading-heading"><span /><span /><span /><span /><span /></div>
      {[0, 1, 2, 3].map((row) => (
        <div className="loading-row" key={row}><span /><span /><span /><span /><span /></div>
      ))}
    </div>
  )
}
