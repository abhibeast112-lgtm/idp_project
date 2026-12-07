import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import LandingPage from './components/LandingPage'
import ReviewPage from './Pages/ReviewPage'
import UploadPage from './Pages/UploadPage'
import './App.css'

function App() {
  return (
    <>
    <div className="App">
      <Navbar />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/review" element={<ReviewPage />} />
        <Route path="/upload" element={<UploadPage />} />
      </Routes>
    </div>
    </>
  )
}

export default App
