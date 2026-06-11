import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import L from 'leaflet'
import './index.css'

window.L = L

const loadMarkerCluster = () => {
  return new Promise((resolve) => {
    const script = document.createElement('script')
    script.src = "https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/leaflet.markercluster.js"
    script.onload = () => {
      console.log('MarkerCluster script loaded and bound to bundled Leaflet')
      resolve()
    }
    document.head.appendChild(script)
  })
}

loadMarkerCluster().then(() => {
  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  )
})
