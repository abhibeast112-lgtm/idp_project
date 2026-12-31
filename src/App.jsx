import { useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import LandingPage from './components/LandingPage'
import IntroAnimation from './components/IntroAnimation'
import ReviewPage from './Pages/ReviewPage'
import UploadPage from './Pages/UploadPage'
import HistoryPage from './Pages/HistoryPage'
import SettingsPage from './Pages/SettingsPage'
import AuthPage from './Pages/AuthPage'
import RequireAuth from './components/RequireAuth'
import RequireDaily from './components/RequireDaily'
import ReportPage from './Pages/ReportPage'
import FeedPage from './Pages/FeedPage'
import ProfilePage from './Pages/ProfilePage'
import './App.css'

function App() {
  const [showIntro, setShowIntro] = useState(true)

  return (
    <>
      {showIntro && <IntroAnimation onComplete={() => setShowIntro(false)} />}
      <div className="App">
        <Navbar />
        <Routes>
          <Route path="/" element={<RequireDaily><LandingPage /></RequireDaily>} />
          <Route path="/review" element={<RequireAuth><ReviewPage /></RequireAuth>} />
          <Route path="/ads/:adId" element={<RequireAuth><RequireDaily><ReportPage /></RequireDaily></RequireAuth>} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/feed" element={<RequireAuth><RequireDaily><FeedPage /></RequireDaily></RequireAuth>} />
          <Route path="/u/:handle" element={<RequireAuth><RequireDaily><ProfilePage /></RequireDaily></RequireAuth>} />
          <Route path="/upload" element={<RequireAuth><RequireDaily><UploadPage /></RequireDaily></RequireAuth>} />
          <Route path="/history" element={<RequireAuth><RequireDaily><HistoryPage /></RequireDaily></RequireAuth>} />
          <Route path="/settings" element={<RequireDaily><SettingsPage /></RequireDaily>} />
        </Routes>
      </div>
    </>
  )
}

export default App
