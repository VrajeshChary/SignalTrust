import { useState } from 'react'
import './styles/theme.css'
import Sandbox from './pages/Sandbox'

function App() {
  const [sandbox, setSandbox] = useState(false)

  if (sandbox) {
    return <Sandbox onBack={() => setSandbox(false)} />
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand">
          <img src="/logo.jpg" alt="SignalTrust Logo" className="brand-mark-img" />
          <span>SignalTrust</span>
        </div>

        <span className="status">
          SYSTEM ONLINE
        </span>
      </header>

      <section className="hero">
        <p className="eyebrow">AUTONOMOUS RISK INTELLIGENCE</p>

        <h1>Trust should be earned by evidence.</h1>

        <p className="hero-copy">
          SignalTrust measures which AI signals actually influence decisions,
          then rewards useful signals and starves noise.
        </p>

        <div className="live-indicator">
          <span className="live-dot"></span>
          CONSENSUS ENGINE ACTIVE
        </div>

        <div className="hero-actions">
          <button onClick={() => setSandbox(true)}>
            OPEN RISK ENGINE
          </button>

          <span>4 risk signals · 1 consensus engine</span>
        </div>
      </section>
    </main>
  )
}

export default App