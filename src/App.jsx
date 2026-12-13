import { useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import LandingPage from './components/LandingPage'
import IntroAnimation from './components/IntroAnimation'
import ReviewPage from './Pages/ReviewPage'
import UploadPage from './Pages/UploadPage'
import HistoryPage from './Pages/HistoryPage'
import SettingsPage from './Pages/SettingsPage'
import { AdsProvider } from './context/AdsContext'
import './App.css'

function App() {
  const [showIntro, setShowIntro] = useState(true)

  return (
    <AdsProvider>
      {showIntro && <IntroAnimation onComplete={() => setShowIntro(false)} />}
      <div className="App">
        <Navbar />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/review" element={<ReviewPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </div>
    </AdsProvider>
  )
}

export default App
