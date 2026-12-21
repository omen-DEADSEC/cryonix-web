import { useEffect, useState } from 'react'

import { getReports } from '../../api/dashboard'
import { readApiError } from '../../api/client'
import Alert from '../../components/Alert'
import Button from '../../components/Button'
import PageHeader from '../../components/dashboard/PageHeader'
import ReportDialog from '../../components/dashboard/ReportDialog'
import { FileIcon } from '../../components/icons'

// DR-03 (FC-94), Figma W20: reports for a chosen valley and date range, as PDF or CSV.
export default function ReportsPage() {
  const [reports, setReports] = useState([])
  const [error, setError] = useState(null)
  const [chosen, setChosen] = useState(null)

  useEffect(() => {
    getReports()
      .then(setReports)
      .catch((failure) => setError(readApiError(failure).message))
  }, [])

  return (
    <>
      <PageHeader title="Reports" subtitle="Download summaries for meetings and field teams" />
      <Alert kind="error">{error}</Alert>
      <ul className="card-grid">
        {reports.map((report) => (
          <li key={report.key} className="card report-card">
            <span className="report-card__icon">
              <FileIcon width={22} height={22} />
            </span>
            <h2 className="report-card__title">{report.title}</h2>
            <p className="report-card__text">{report.description}</p>
            <Button variant="secondary" onClick={() => setChosen(report)}>
              Download
            </Button>
          </li>
        ))}
      </ul>
      {chosen && <ReportDialog report={chosen} onClose={() => setChosen(null)} />}
    </>
  )
}
