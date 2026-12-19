import { useState } from 'react'
import './App.css'
import LoginPage from './pages/LoginPage'
import SignupPage from './pages/SignupPage'
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Home from './pages/Home';
import ProtectedRoute from './components/ProtectedRoute';
import PermissionsPage from './pages/PermissionsPage';
import CreateManageProduct from './pages/CreateManageProduct';
import AnalyticsPage from './pages/AnalyticsPage';
function App() {
  const [count, setCount] = useState(0)

  return (
  <Router>
    <Routes>
      <Route path="/" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route
          path="/home"
          element={
            <ProtectedRoute>
              <Home />
            </ProtectedRoute>
          }
        />
        <Route
          path="/permissions"
          element={
            <ProtectedRoute requireAdmin={true}>
              <PermissionsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/products"
          element={
            <ProtectedRoute requireAdmin={true}>
              <CreateManageProduct />
            </ProtectedRoute>
          }
        />
        <Route
          path="/analytics"
          element={
            <ProtectedRoute>
              <AnalyticsPage />
            </ProtectedRoute>
          }
        />
    </Routes>
  </Router>
  )
}

export default App
