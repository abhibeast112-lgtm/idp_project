import { StrictMode } from 'react' //Checks for bugs
import { BrowserRouter } from 'react-router-dom'
import { createRoot } from 'react-dom/client' //converts react code to HTML elements
import './index.css'
import App from './App.jsx'
import { AuthProvider } from './context/AuthContext.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
//Gives control of the element. Basically the app will live here. Here means in index.html .