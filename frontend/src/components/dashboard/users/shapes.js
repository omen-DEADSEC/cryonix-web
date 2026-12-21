import PropTypes from 'prop-types'

// Shapes of the rows the /api/users/ and /api/organisations/ endpoints return.

export const organisationShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  name: PropTypes.string.isRequired,
})

export const userShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  full_name: PropTypes.string,
  email: PropTypes.string.isRequired,
  role: PropTypes.string.isRequired,
  organisation: PropTypes.number,
  status: PropTypes.string.isRequired,
})

export const requestShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  full_name: PropTypes.string.isRequired,
  email: PropTypes.string.isRequired,
  organisation: PropTypes.string.isRequired,
  reason: PropTypes.string.isRequired,
})

/** Organisation id from a form select ('' means none), as the server expects it. */
export const organisationValue = (value) => (value === '' || value == null ? null : Number(value))
