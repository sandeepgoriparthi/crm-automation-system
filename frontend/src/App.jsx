import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Leads from './pages/Leads'
import Workflows from './pages/Workflows'
import SyncLogs from './pages/SyncLogs'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="leads" element={<Leads />} />
          <Route path="workflows" element={<Workflows />} />
          <Route path="sync" element={<SyncLogs />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
