import { useState } from 'react'

function simCls(sim) {
  if (sim >= 0.65) return 'sim-high'
  if (sim >= 0.5) return 'sim-mid'
  return 'sim-low'
}

/**
 * Explainable-scoring panel: for each job requirement, shows the closest
 * resume evidence (matched) or flags it as a gap.
 */
export default function ScoreExplanation({ matches }) {
  const [open, setOpen] = useState(false)
  if (!matches || matches.length === 0) return null

  const matched = matches.filter((m) => m.status === 'matched')
  const gaps = matches.filter((m) => m.status !== 'matched')

  return (
    <div className="explanation">
      <button type="button" className="linklike" onClick={() => setOpen(!open)}>
        {open ? 'Hide' : 'Why this score?'} ({matched.length} matched · {gaps.length} gaps)
      </button>
      {open && (
        <div className="explanation-body">
          {matched.length > 0 && (
            <>
              <h4>Evidence in resume</h4>
              <ul className="match-list">
                {matched.map((m, i) => (
                  <li key={i} className="match-item match-ok">
                    <div className="match-req">
                      <span className="match-status">✓</span> {m.requirement}
                      {m.source === 'required_skill' && <span className="tag">required skill</span>}
                      <span className={`sim ${simCls(m.similarity)}`}>{Math.round(m.similarity * 100)}%</span>
                    </div>
                    {m.resume_excerpt && <blockquote>“{m.resume_excerpt}”</blockquote>}
                  </li>
                ))}
              </ul>
            </>
          )}
          {gaps.length > 0 && (
            <>
              <h4>Gaps</h4>
              <ul className="match-list">
                {gaps.map((m, i) => (
                  <li key={i} className="match-item match-gap">
                    <div className="match-req">
                      <span className="match-status">✗</span> {m.requirement}
                      {m.source === 'required_skill' && <span className="tag tag-gap">required skill</span>}
                      <span className={`sim ${simCls(m.similarity)}`}>{Math.round(m.similarity * 100)}%</span>
                    </div>
                    <p className="muted">No strong evidence found in the resume.</p>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </div>
  )
}
