import { useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Check,
  CircleHelp,
  Network,
  RefreshCw,
  Router,
  Server,
  Wifi,
  X,
} from 'lucide-react'
import './Dashboard.css'

type Device = {
  device_id: number | string
  name: string
  device_type: string
  ip_address: string
  status: 'online' | 'offline'
}

type LoadState = 'loading' | 'ready' | 'empty' | 'error'

function TypeIcon({ type }: { type: string }) {
  if (type === 'router') return <Router aria-hidden="true" size={17} />
  if (type === 'switch') return <Network aria-hidden="true" size={17} />
  if (type === 'server') return <Server aria-hidden="true" size={17} />
  return <CircleHelp aria-hidden="true" size={17} />
}

export default function Dashboard() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [refreshKey, setRefreshKey] = useState(0)
  const [refreshing, setRefreshing] = useState(false)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(`The API returned HTTP ${response.status}.`)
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
  }, [refreshKey])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length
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
        </section>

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

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="section-heading">
            <div>
              <h2 id="inventory-title">All devices</h2>
              <p>Inventory records from the NetPulse API</p>
            </div>
            <span className="record-count" aria-live="polite">
              {loadState === 'ready' ? `${devices.length} records` : loadState === 'empty' ? '0 records' : ' '}
            </span>
          </div>

          {loadState === 'loading' && <LoadingTable />}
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
          {loadState === 'ready' && (
            <div className="table-scroll">
              <table className="device-table">
                <thead>
                  <tr><th scope="col">ID</th><th scope="col">DEVICE</th><th scope="col">TYPE</th><th scope="col">IP ADDRESS</th><th scope="col">STATUS</th></tr>
                </thead>
                <tbody>
                  {devices.map((device) => (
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
