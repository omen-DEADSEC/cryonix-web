import PropTypes from 'prop-types'

import EmptyState from '../../components/dashboard/EmptyState'
import PageHeader from '../../components/dashboard/PageHeader'

// Menu items whose stories come in later sprints open this page.
export default function LaterPage({ title }) {
  return (
    <>
      <PageHeader title={title} />
      <div className="card">
        <EmptyState
          title="This page comes in a later sprint"
          text="It is in the design and the product backlog. Reports, notifications, settings and the audit log work now."
        />
      </div>
    </>
  )
}

LaterPage.propTypes = {
  title: PropTypes.string.isRequired,
}
