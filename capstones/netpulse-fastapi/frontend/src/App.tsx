import Dashboard from './Dashboard.tsx'
import { useAuth } from './auth/AuthContext'
import LoginPage from './components/LoginPage.tsx'

export default function App() {
  const { profile } = useAuth()
  return profile ? <Dashboard /> : <LoginPage />
}