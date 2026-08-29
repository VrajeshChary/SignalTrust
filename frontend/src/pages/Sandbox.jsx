import { useState, useEffect } from 'react'
import { getScenarios, runSimulation, resetDemo, getAgents, getDecisions, analyzeWithAI } from '../services/api'

function Sandbox({ onBack }) {
    const [mode, setMode] = useState('simulation') // 'simulation' | 'ai_analyzer'

    // Simulation states
    const [scenarios, setScenarios] = useState([])
    const [selectedScenario, setSelectedScenario] = useState(null)
    const [signals, setSignals] = useState([])
    const [actualResult, setActualResult] = useState('FRAUD')
    const [result, setResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)

    // AI Fraud Analyzer states
    const [aiTx, setAiTx] = useState({
        amount: 50000,
        location: 'Hyderabad',
        device_new: 'true',
        login_time: '3 AM',
    })
    const [aiActualResult, setAiActualResult] = useState('FRAUD')
    const [aiResult, setAiResult] = useState(null)
    const [aiLoading, setAiLoading] = useState(false)
    const [aiError, setAiError] = useState(null)

    // Global Ledger states
    const [agents, setAgents] = useState([])
    const [decisions, setDecisions] = useState([])

    const refreshData = async () => {
        try {
            const [agentsData, decisionsData] = await Promise.all([
                getAgents(),
                getDecisions(),
            ])
            if (Array.isArray(agentsData)) {
                const sorted = [...agentsData].sort((a, b) =>
                    b.trust_score !== a.trust_score
                        ? b.trust_score - a.trust_score
                        : b.token_balance - a.token_balance
                )
                setAgents(sorted)
            }
            if (Array.isArray(decisionsData)) {
                setDecisions([...decisionsData].reverse())
            }
        } catch (err) {
            console.error('Failed to sync network state:', err)
        }
    }

    const selectScenario = (item) => {
        setSelectedScenario(item)
        setResult(null)
        setError(null)
        if (item?.scenario) {
            setSignals(item.scenario.signals || [])
            setActualResult(item.scenario.actual_result || 'FRAUD')
        }
    }

    useEffect(() => {
        let mounted = true
        async function init() {
            try {
                const [scenariosData] = await Promise.all([
                    getScenarios(),
                    refreshData(),
                ])
                if (mounted && scenariosData?.length > 0) {
                    setScenarios(scenariosData)
                    selectScenario(scenariosData[0])
                }
            } catch (err) {
                if (mounted) {
                    console.error('Initial sync error:', err)
                    setError('Backend unreachable. Please check API server connection.')
                }
            }
        }
        init()
        return () => {
            mounted = false
        }
    }, [])

    const handleScenarioChange = (e) => {
        const item = scenarios.find((s) => s.name === e.target.value)
        if (item) selectScenario(item)
    }

    const executeSimulation = async (inputSignals, expectedOutcome) => {
        setLoading(true)
        setError(null)
        try {
            const data = await runSimulation({
                signals: inputSignals.map((s) => ({
                    name: s.name,
                    value: Number(s.value),
                    prediction: s.prediction,
                })),
                actual_result: expectedOutcome,
            })
            setResult(data)
            await refreshData()
        } catch (err) {
            setError(err.message || 'Simulation failed')
        } finally {
            setLoading(false)
        }
    }

    const handleRunDecision = () => {
        if (signals.length > 0) {
            executeSimulation(signals, actualResult)
        }
    }

    const handleRunStressTest = () => {
        const dup = scenarios.find((s) => s.name === 'duplicate_attack')
        const testSignals = dup?.scenario?.signals || [
            { name: 'OpenRouterFraudAgent', value: 0.92, prediction: 'FRAUD' },
            { name: 'LocationRiskAgent', value: 0.85, prediction: 'FRAUD' },
            { name: 'DeviceRiskAgent', value: 0.85, prediction: 'FRAUD' },
            { name: 'SpendingPatternAgent', value: 0.88, prediction: 'FRAUD' },
        ]
        const testActual = dup?.scenario?.actual_result || 'FRAUD'

        if (dup) setSelectedScenario(dup)
        setSignals(testSignals)
        setActualResult(testActual)
        executeSimulation(testSignals, testActual)
    }

    const handleRunAIAnalyze = async () => {
        setAiLoading(true)
        setAiError(null)
        try {
            const payload = {
                transaction: {
                    amount: Number(aiTx.amount) || 0,
                    location: aiTx.location,
                    device_new: aiTx.device_new === 'true' || aiTx.device_new === true,
                    login_time: aiTx.login_time,
                },
                actual_result: aiActualResult,
            }
            const data = await analyzeWithAI(payload)
            setAiResult(data)
            await refreshData()
        } catch (err) {
            setAiError(err.message || 'AI Analysis request failed')
        } finally {
            setAiLoading(false)
        }
    }

    const [resetting, setResetting] = useState(false)

    const handleReset = async () => {
        setResetting(true)
        setError(null)
        setAiError(null)
        try {
            await resetDemo()
            // 1. Clear AI Council analysis result state
            setAiResult(null)
            // 2. Clear Simulation decision state
            setResult(null)
            // 3. Reset telemetry inputs to defaults
            setAiTx({
                amount: 50000,
                location: 'Hyderabad',
                device_new: 'true',
                login_time: '3 AM',
            })
            setAiActualResult('FRAUD')
            // 4. Reset scenario selection
            if (scenarios.length > 0) {
                selectScenario(scenarios[0])
            }
            // 5. Refresh leaderboard and decisions from backend
            await refreshData()
        } catch (err) {
            console.error('Reset failed:', err)
            setError('Reset operation failed. Please check backend connection.')
        } finally {
            setResetting(false)
        }
    }

    // Helper to merge signal evaluations with settlement data
    const getCouncilAgents = () => {
        if (!aiResult) return []
        const evaluations = aiResult.signals_evaluated || [
            {
                name: 'OpenRouterFraudAgent',
                prediction: aiResult.ai_agent_result?.prediction || 'SAFE',
                value: aiResult.ai_agent_result?.value || 0.5,
                reasoning: aiResult.ai_agent_result?.reasoning || '',
            },
        ]
        const settlements = aiResult.agents || []

        return evaluations.map((sig) => {
            const st = settlements.find((s) => s.name === sig.name) || {}
            return {
                name: sig.name,
                prediction: sig.prediction || 'SAFE',
                value: sig.value ?? 0.5,
                reasoning: sig.reasoning || '',
                contribution: st.contribution ?? 0.0,
                tokens: st.tokens || '+0.0',
                trust_change: st.trust_change || '+0.0',
                token_balance: st.token_balance ?? 100.0,
                trust_score: st.trust_score ?? 50.0,
                prediction_correct: st.prediction_correct ?? (sig.prediction === aiResult.decision?.actual_result),
            }
        })
    }

    const councilAgents = getCouncilAgents()

    return (
        <main className="sandbox">
            <header className="sandbox-topbar">
                <button className="back-button" onClick={onBack}>
                    ← BACK
                </button>

                <div className="sandbox-title">
                    <span className="eyebrow">SIGNALTRUST / PROTOCOL</span>
                    <h1>{mode === 'simulation' ? 'Decision / Risk Evaluation' : 'SignalTrust Risk Intelligence Engine'}</h1>
                </div>

                <div className="toolbar-group" style={{ justifyContent: 'flex-end' }}>
                    <button
                        className="back-button"
                        onClick={handleReset}
                        disabled={resetting || loading || aiLoading}
                        style={{ fontSize: '10px' }}
                    >
                        {resetting ? 'RESETTING...' : 'RESET SESSION'}
                    </button>
                    <span className="status">LIVE SYSTEM</span>
                </div>
            </header>

            {/* Mode Switcher Toolbar */}
            <div className="toolbar">
                <div className="toolbar-group">
                    <span className="panel-label">MODULE:</span>
                    <button
                        className={`mode-tab-btn ${mode === 'simulation' ? 'active' : ''}`}
                        onClick={() => setMode('simulation')}
                    >
                        MULTI-AGENT CONSENSUS
                    </button>
                    <button
                        className={`mode-tab-btn ${mode === 'ai_analyzer' ? 'active' : ''}`}
                        onClick={() => setMode('ai_analyzer')}
                    >
                        RISK INTELLIGENCE (4 SIGNALS)
                    </button>
                </div>

                {mode === 'simulation' ? (
                    <div className="toolbar-group">
                        <span className="panel-label">SCENARIO:</span>
                        <select
                            className="select-input"
                            value={selectedScenario?.name || ''}
                            onChange={handleScenarioChange}
                        >
                            {scenarios.map((s) => (
                                <option key={s.name} value={s.name}>
                                    {s.description || s.name}
                                </option>
                            ))}
                        </select>

                        <span className="panel-label">GROUND TRUTH:</span>
                        <select
                            className="select-input text-signal font-bold"
                            value={actualResult}
                            onChange={(e) => setActualResult(e.target.value)}
                        >
                            <option value="FRAUD">FRAUD</option>
                            <option value="SAFE">SAFE</option>
                        </select>
                    </div>
                ) : (
                    <div className="toolbar-group">
                        <span className="panel-label">TARGET TRUTH:</span>
                        <select
                            className="select-input text-signal font-bold"
                            value={aiActualResult}
                            onChange={(e) => setAiActualResult(e.target.value)}
                        >
                            <option value="FRAUD">FRAUD</option>
                            <option value="SAFE">SAFE</option>
                        </select>
                    </div>
                )}
            </div>

            {error && <div className="error-banner">Simulation Error: {error}</div>}
            {aiError && <div className="error-banner">AI Error: {aiError}</div>}

            {/* View 1: Multi-Agent Consensus Simulation */}
            {mode === 'simulation' && (
                <section className="decision-layout">
                    <div className="decision-main panel">
                        <div className="panel-header">
                            <span className="panel-label">DECIDER</span>
                            <span className="panel-meta">CONSENSUS ENGINE</span>
                        </div>

                        <div className="decision-result">
                            <span className="decision-label">CURRENT OUTPUT</span>
                            <strong>
                                {loading ? 'CALCULATING...' : result ? result.decision : 'AWAITING INPUT'}
                            </strong>

                            {/* Consensus Meter */}
                            <div className="consensus-meter">
                                <div className="meter-percentage-row">
                                    <span className="panel-label">CONSENSUS CONFIDENCE</span>
                                    <span className={`meter-percentage-large ${result ? (result.decision === 'FRAUD' ? 'text-danger' : 'text-signal') : 'text-muted'}`}>
                                        {result ? `${(result.decision_score * 100).toFixed(1)}%` : '--%'}
                                    </span>
                                </div>

                                <div className="meter-scale-track">
                                    <div className="meter-threshold-line"></div>
                                    <div
                                        className={`meter-scale-fill ${result ? (result.decision === 'FRAUD' ? 'fraud' : 'safe') : ''}`}
                                        style={{
                                            width: `${result ? Math.min(100, Math.max(0, result.decision_score * 100)) : 0}%`,
                                        }}
                                    ></div>
                                </div>

                                <div className="meter-labels-row">
                                    <span>0% (SAFE)</span>
                                    <span className="threshold-marker-label">| 50% THRESHOLD</span>
                                    <span>100% (FRAUD)</span>
                                </div>

                                {result && (
                                    <span className="panel-meta text-signal" style={{ display: 'block', marginTop: '10px' }}>
                                        GROUND TRUTH: {result.actual_result} · {result.decision === result.actual_result ? 'VERIFIED MATCH' : 'DIVERGENT'}
                                    </span>
                                )}
                            </div>
                        </div>

                        <div className="action-row">
                            <button
                                className="run-button"
                                onClick={handleRunDecision}
                                disabled={loading || signals.length === 0}
                            >
                                {loading ? 'PROCESSING...' : 'RUN DECISION'}
                            </button>

                            <button
                                className="run-button stress-button"
                                onClick={handleRunStressTest}
                                disabled={loading}
                            >
                                {loading ? 'TESTING...' : 'RUN STRESS TEST'}
                            </button>
                        </div>
                    </div>

                    <aside className="signal-panel panel">
                        <div className="panel-header">
                            <span className="panel-label">SIGNALS</span>
                            <span className="panel-meta">{signals.length.toString().padStart(2, '0')} CONNECTED</span>
                        </div>

                        <div className="signal-list">
                            {signals.map((sig, idx) => (
                                <div className="signal-row" key={idx}>
                                    <span>{sig.name}</span>
                                    <span className={sig.prediction === 'FRAUD' ? 'text-danger' : 'text-signal'}>
                                        {sig.prediction || (sig.value >= 0.5 ? 'FRAUD' : 'SAFE')} ({sig.value})
                                    </span>
                                </div>
                            ))}
                        </div>
                    </aside>
                </section>
            )}

            {/* View 2: Real Multi-Agent AI Council Fraud Analyzer */}
            {mode === 'ai_analyzer' && (
                <>
                    {/* Top Section: Telemetry Form + AI Council Visual Architecture */}
                    <section className="decision-layout">
                        {/* Left: Input telemetry form */}
                        <div className="decision-main panel">
                            <div className="panel-header">
                                <span className="panel-label">TRANSACTION TELEMETRY INPUT</span>
                                <span className="panel-meta">LIVE INFERENCE WORKSPACE</span>
                            </div>

                            <div className="form-grid">
                                <div className="form-field">
                                    <label>AMOUNT ($ USD)</label>
                                    <input
                                        type="number"
                                        className="text-input font-bold"
                                        value={aiTx.amount}
                                        onChange={(e) => setAiTx({ ...aiTx, amount: e.target.value })}
                                    />
                                </div>

                                <div className="form-field">
                                    <label>LOCATION</label>
                                    <input
                                        type="text"
                                        className="text-input"
                                        value={aiTx.location}
                                        onChange={(e) => setAiTx({ ...aiTx, location: e.target.value })}
                                    />
                                </div>

                                <div className="form-field">
                                    <label>NEW DEVICE?</label>
                                    <select
                                        className="select-input font-bold"
                                        value={aiTx.device_new}
                                        onChange={(e) => setAiTx({ ...aiTx, device_new: e.target.value })}
                                    >
                                        <option value="true">YES (Unrecognized)</option>
                                        <option value="false">NO (Known Device)</option>
                                    </select>
                                </div>

                                <div className="form-field">
                                    <label>LOGIN TIME</label>
                                    <input
                                        type="text"
                                        className="text-input"
                                        value={aiTx.login_time}
                                        onChange={(e) => setAiTx({ ...aiTx, login_time: e.target.value })}
                                    />
                                </div>
                            </div>

                            <div className="action-row">
                                <button
                                    className="run-button"
                                    onClick={handleRunAIAnalyze}
                                    disabled={aiLoading}
                                >
                                    {aiLoading ? 'EVALUATING RISK SIGNALS...' : '▶ EVALUATE TRANSACTION RISK'}
                                </button>
                            </div>
                        </div>

                        {/* Right: Consensus Engine Decider Outcome */}
                        <aside className="signal-panel panel">
                            <div className="panel-header">
                                <span className="panel-label">RISK CONSENSUS</span>
                                <span className="panel-meta">
                                    {aiResult ? `${councilAgents.length} SIGNALS EVALUATED` : 'AWAITING RUN'}
                                </span>
                            </div>

                            {!aiResult ? (
                                <div className="ledger-empty">
                                    <span>Awaiting transaction telemetry. Submit an event to begin risk evaluation.</span>
                                </div>
                            ) : (
                                <div className="consensus-meter-pro">
                                    <div className="meter-top-row">
                                        <div>
                                            <span className="panel-label">FINAL DECISION</span>
                                            <div className={`pro-verdict-title ${aiResult.decision?.outcome === 'FRAUD' ? 'text-danger' : 'text-signal'}`}>
                                                {aiResult.decision?.outcome === 'FRAUD' ? 'FRAUD DETECTED' : 'TRANSACTION SAFE'}
                                            </div>
                                            <span className="consensus-agents-count">4 risk signals reached consensus</span>
                                        </div>

                                        <div className="pro-score-box">
                                            <span className="panel-label">CONSENSUS SCORE</span>
                                            <div className={`pro-score-val ${aiResult.decision?.outcome === 'FRAUD' ? 'text-danger' : 'text-signal'}`}>
                                                {((aiResult.decision?.consensus_score ?? 0.5) * 100).toFixed(1)}%
                                            </div>
                                        </div>
                                    </div>

                                    {/* Large Visual Meter (FRAUD = Red state / SAFE = Green state) */}
                                    <div className="meter-scale-track large-track">
                                        <div className="meter-threshold-line"></div>
                                        <div
                                            className={`meter-scale-fill ${aiResult.decision?.outcome === 'FRAUD' ? 'fraud' : 'safe'}`}
                                            style={{ width: `${Math.min(100, Math.max(0, (aiResult.decision?.consensus_score ?? 0.5) * 100))}%` }}
                                        ></div>
                                    </div>

                                    <div className="meter-labels-row">
                                        <span className="text-signal">0% SAFE</span>
                                        <span className="threshold-marker-label">| 50% THRESHOLD</span>
                                        <span className="text-danger">100% FRAUD</span>
                                    </div>

                                    {/* Under meter: all 4 agents with small confidence indicators */}
                                    <div className="council-mini-signals">
                                        {councilAgents.map((ag, idx) => (
                                            <div className="council-mini-item" key={idx}>
                                                <div className="council-mini-top">
                                                    <span className="council-mini-name">{ag.name}</span>
                                                    <span className={`council-mini-pred ${ag.prediction === 'FRAUD' ? 'text-danger' : 'text-signal'}`}>
                                                        {ag.prediction} ({(ag.value * 100).toFixed(0)}%)
                                                    </span>
                                                </div>
                                                <div className="council-mini-track">
                                                    <div
                                                        className={`council-mini-fill ${ag.prediction === 'FRAUD' ? 'fraud' : 'safe'}`}
                                                        style={{ width: `${Math.min(100, Math.max(0, ag.value * 100))}%` }}
                                                    ></div>
                                                </div>
                                            </div>
                                        ))}
                                    </div>

                                    <div style={{ marginTop: '14px', font: '11px monospace', paddingTop: '10px', borderTop: '1px solid rgba(203, 245, 239, 0.1)' }}>
                                        <span className="panel-label">GROUND TRUTH TARGET: </span>
                                        <strong className={aiResult.decision?.actual_result === 'FRAUD' ? 'text-danger' : 'text-signal'}>
                                            {aiResult.decision?.actual_result}
                                        </strong>
                                        <span className="text-muted"> · {aiResult.decision?.outcome === aiResult.decision?.actual_result ? '✓ CONSENSUS ACCURATE' : '✗ DIVERGENT'}</span>
                                    </div>
                                </div>
                            )}
                        </aside>
                    </section>

                    {/* Visual Risk Architecture Section */}
                    <section className="panel" style={{ marginTop: '16px' }}>
                        <div className="panel-header">
                            <span className="panel-label">MULTI-AGENT RISK ARCHITECTURE</span>
                            <span className="panel-meta">4 RISK SIGNALS → SIGNALTRUST CONSENSUS ENGINE</span>
                        </div>

                        <div className="ai-council-diagram">
                            <div className="council-grid">
                                <div className="council-node">
                                    <div className="council-node-header">
                                        <span>OpenRouterFraudAgent</span>
                                        <span className="council-badge text-signal">LLM REASONER</span>
                                    </div>
                                    <span className="text-muted" style={{ fontSize: '10px' }}>Global financial reasoning & contextual narrative</span>
                                </div>

                                <div className="council-node">
                                    <div className="council-node-header">
                                        <span>LocationRiskAgent</span>
                                        <span className="council-badge text-accent">GEO SENTINEL</span>
                                    </div>
                                    <span className="text-muted" style={{ fontSize: '10px' }}>Anomalous geography & impossible travel detection</span>
                                </div>

                                <div className="council-node">
                                    <div className="council-node-header">
                                        <span>DeviceRiskAgent</span>
                                        <span className="council-badge text-signal">DEVICE SENTINEL</span>
                                    </div>
                                    <span className="text-muted" style={{ fontSize: '10px' }}>Hardware novelty & device trust profiles</span>
                                </div>

                                <div className="council-node">
                                    <div className="council-node-header">
                                        <span>SpendingPatternAgent</span>
                                        <span className="council-badge text-accent">VELOCITY SENTINEL</span>
                                    </div>
                                    <span className="text-muted" style={{ fontSize: '10px' }}>High-value deviation & spending velocity rules</span>
                                </div>
                            </div>

                            <div className="council-arrow-row">
                                ▼ ▼ ▼ SUBMIT SIGNALS TO CONSENSUS ENGINE & DIRECTIONAL SHAPLEY ATTRIBUTION ▼ ▼ ▼
                            </div>
                        </div>

                        {/* 4 Agent Individual Verdict & Reasoning Cards */}
                        {aiResult && (
                            <div className="agent-cards-grid">
                                {councilAgents.map((ag, idx) => (
                                    <div className="agent-card" key={idx}>
                                        <div className="agent-card-top">
                                            <div>
                                                <span className="panel-label" style={{ fontSize: '9px', display: 'block' }}>AGENT #{idx + 1}</span>
                                                <span className="agent-card-name">{ag.name}</span>
                                            </div>
                                            <span className={`agent-card-verdict ${ag.prediction === 'FRAUD' ? 'text-danger' : 'text-signal'}`}>
                                                {ag.prediction === 'FRAUD' ? 'FRAUD' : 'SAFE'}
                                            </span>
                                        </div>

                                        <div className="agent-stats-row">
                                            <div className="agent-stat">
                                                <span className="agent-stat-label">CONFIDENCE</span>
                                                <span className={`agent-stat-value ${ag.prediction === 'FRAUD' ? 'text-danger' : 'text-signal'}`}>
                                                    {(ag.value * 100).toFixed(1)}%
                                                </span>
                                            </div>
                                            <div className="agent-stat">
                                                <span className="agent-stat-label">SHAPLEY CONTRIB</span>
                                                <span className="agent-stat-value text-signal">
                                                    {(ag.contribution * 100).toFixed(1)}%
                                                </span>
                                            </div>
                                            <div className="agent-stat">
                                                <span className="agent-stat-label">TOKEN REWARD</span>
                                                <span className={`agent-stat-value ${ag.tokens.startsWith('+') ? 'text-signal' : 'text-danger'}`}>
                                                    {ag.tokens}
                                                </span>
                                            </div>
                                        </div>

                                        <div className="ai-reasoning-box" style={{ margin: '0', fontSize: '11px' }}>
                                            <span className="panel-label" style={{ display: 'block', marginBottom: '2px', fontSize: '9px' }}>REASONING:</span>
                                            <span>{ag.reasoning}</span>
                                        </div>

                                        <div style={{ font: '10px monospace', display: 'flex', justifyContent: 'space-between' }}>
                                            <span className="text-muted">TRUST: <strong className={ag.trust_change.startsWith('+') ? 'text-signal' : 'text-danger'}>{ag.trust_change}</strong> ({ag.trust_score.toFixed(1)})</span>
                                            <span className={ag.prediction_correct ? 'text-signal font-bold' : 'text-danger font-bold'}>
                                                {ag.prediction_correct ? '✓ REWARDED' : '✗ PENALIZED'}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </section>

                    {/* Risk Attribution & Settlement Table */}
                    {aiResult && (
                        <section className="ledger panel">
                            <div className="panel-header">
                                <span className="panel-label">RISK ATTRIBUTION & SETTLEMENT LEDGER</span>
                                <span className="panel-meta">4 RISK SIGNALS ATTRIBUTED & SETTLED</span>
                            </div>

                            <div className="table-wrap">
                                <table className="data-table">
                                    <thead>
                                        <tr>
                                            <th>AGENT NAME</th>
                                            <th>PREDICTION</th>
                                            <th>CONFIDENCE</th>
                                            <th>SHAPLEY CONTRIBUTION</th>
                                            <th>TOKEN REWARD</th>
                                            <th>TRUST DELTA</th>
                                            <th>TREASURY BALANCE</th>
                                            <th>STATUS</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {councilAgents.map((agent, idx) => (
                                            <tr key={idx}>
                                                <td className="font-bold">{agent.name}</td>
                                                <td className={agent.prediction === 'FRAUD' ? 'text-danger' : 'text-signal'}>
                                                    {agent.prediction}
                                                </td>
                                                <td>{(agent.value * 100).toFixed(1)}%</td>
                                                <td className="text-signal">{(agent.contribution * 100).toFixed(1)}%</td>
                                                <td className={`font-bold ${agent.tokens.startsWith('+') ? 'text-signal' : 'text-danger'}`}>
                                                    {agent.tokens}
                                                </td>
                                                <td className={agent.trust_change.startsWith('+') ? 'text-signal' : 'text-danger'}>
                                                    {agent.trust_change}
                                                </td>
                                                <td>{agent.token_balance.toFixed(2)} ST</td>
                                                <td>
                                                    <span className={agent.prediction_correct ? 'text-signal' : 'text-danger'}>
                                                        {agent.prediction_correct ? '✓ REWARDED' : '✗ PENALIZED'}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </section>
                    )}
                </>
            )}

            {/* Contribution Ledger (Simulation mode only) */}
            {mode === 'simulation' && (
                <section className="ledger panel">
                    <div className="panel-header">
                        <span className="panel-label">CONTRIBUTION LEDGER</span>
                        <span className="panel-meta">
                            {result ? `${result.agents.length} SETTLED` : 'NO RUNS YET'}
                        </span>
                    </div>

                    {!result ? (
                        <div className="ledger-empty">
                            <span>Awaiting consensus run. Attribution metrics will compute after evaluation.</span>
                        </div>
                    ) : (
                        <div className="table-wrap">
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th>AGENT</th>
                                        <th>CONTRIBUTION</th>
                                        <th>TOKEN REWARD</th>
                                        <th>TRUST DELTA</th>
                                        <th>NEW TRUST</th>
                                        <th>STATUS</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {result.agents.map((agent, idx) => (
                                        <tr key={idx}>
                                            <td className="font-bold">{agent.name}</td>
                                            <td className="text-signal">{(agent.contribution * 100).toFixed(1)}%</td>
                                            <td className={`font-bold ${agent.tokens.startsWith('+') ? 'text-signal' : 'text-danger'}`}>
                                                {agent.tokens}
                                            </td>
                                            <td className={agent.trust_change.startsWith('+') ? 'text-signal' : 'text-danger'}>
                                                {agent.trust_change}
                                            </td>
                                            <td>{agent.trust_score.toFixed(1)}</td>
                                            <td>
                                                <span className={agent.prediction_correct ? 'text-signal' : 'text-danger'}>
                                                    {agent.prediction_correct ? '✓ REWARDED' : '✗ PENALIZED'}
                                                </span>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </section>
            )}

            {/* Global Reputation Leaderboard */}
            <section className="ledger panel">
                <div className="panel-header">
                    <span className="panel-label">AGENT REPUTATION LEADERBOARD</span>
                    <span className="panel-meta">{agents.length} AGENTS RANKED</span>
                </div>

                {agents.length === 0 ? (
                    <div className="ledger-empty">
                        <span>No registered risk models detected in network.</span>
                    </div>
                ) : (
                    <div className="table-wrap">
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>RANK</th>
                                    <th>AGENT NAME</th>
                                    <th>AGENT TYPE</th>
                                    <th>TRUST SCORE</th>
                                    <th>TOKEN BALANCE</th>
                                </tr>
                            </thead>
                            <tbody>
                                {agents.map((agent, idx) => (
                                    <tr key={agent.id || idx}>
                                        <td className={idx === 0 ? 'text-signal font-bold' : 'text-muted'}>
                                            #{idx + 1}
                                        </td>
                                        <td className="font-bold">{agent.name}</td>
                                        <td className="text-muted">{agent.agent_type}</td>
                                        <td className="text-signal font-bold">{agent.trust_score.toFixed(1)} / 100</td>
                                        <td>{agent.token_balance.toFixed(2)} ST</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </section>

            {/* Global Decision Audit Ledger */}
            <section className="ledger panel">
                <div className="panel-header">
                    <span className="panel-label">DECISION AUDIT LEDGER</span>
                    <span className="panel-meta">{decisions.length} ENTRIES</span>
                </div>

                {decisions.length === 0 ? (
                    <div className="ledger-empty">
                        <span>No verified decisions recorded. Audit trail will populate after evaluation.</span>
                    </div>
                ) : (
                    <div className="table-wrap">
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>AGENT NAME</th>
                                    <th>PREDICTION</th>
                                    <th>ACTUAL RESULT</th>
                                    <th>CONTRIBUTION</th>
                                    <th>TOKEN REWARD</th>
                                </tr>
                            </thead>
                            <tbody>
                                {decisions.map((entry) => {
                                    const isPositive = entry.token_reward != null && entry.token_reward >= 0
                                    const tokenStr = entry.token_reward != null
                                        ? (isPositive ? `+${entry.token_reward.toFixed(2)}` : entry.token_reward.toFixed(2))
                                        : '0.00'

                                    return (
                                        <tr key={entry.id}>
                                            <td className="text-muted">#{entry.id}</td>
                                            <td className="font-bold">{entry.agent_name}</td>
                                            <td className="text-signal">{entry.prediction}</td>
                                            <td>{entry.actual_result || 'PENDING'}</td>
                                            <td>{(entry.contribution_score * 100).toFixed(1)}%</td>
                                            <td className={`font-bold ${isPositive ? 'text-signal' : 'text-danger'}`}>
                                                {tokenStr}
                                            </td>
                                        </tr>
                                    )
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </section>
        </main>
    )
}

export default Sandbox