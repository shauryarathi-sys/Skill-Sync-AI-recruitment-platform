export default function ScoreBadge({ score }) {
  if (score === null || score === undefined) {
    return <span className="badge badge-gray">Scoring…</span>
  }
  const pct = Math.round(score * 100)
  const cls = pct >= 75 ? 'badge-green' : pct >= 50 ? 'badge-yellow' : 'badge-red'
  return <span className={`badge ${cls}`}>{pct}% match</span>
}
