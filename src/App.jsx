import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import LandingPage from './components/LandingPage'
import ReviewPage from './Pages/ReviewPage'
import UploadPage from './Pages/UploadPage'
import HistoryPage from './Pages/HistoryPage'
import SettingsPage from './Pages/SettingsPage'
import AuthPage from './Pages/AuthPage'
import RequireAuth from './components/RequireAuth'
import { AdsProvider } from './context/AdsContext'
import './App.css'

function App() {
  return (
    <AdsProvider>
      <div className="App">
        <Navbar />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/review" element={<RequireAuth><ReviewPage /></RequireAuth>} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </div>
    </AdsProvider>
  )
}

export default App
