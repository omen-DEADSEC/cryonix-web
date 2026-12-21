import PropTypes from 'prop-types'

import { STAFF_ROLE_OPTIONS } from '../../../dashboard/format'
import SelectField from '../../SelectField'
import { organisationShape } from './shapes'

// Role and organisation of an account. Organisation staff must have an organisation (AC-08),
// whose valleys are the only ones they see; administrators and officers see all valleys.
export default function RoleFields({ form, organisations, errors, onChange, roleHint, locked }) {
  const organisationOptions = [
    { value: '', label: form.role === 'staff' ? 'Choose an organisation' : 'None' },
    ...organisations.map((organisation) => ({ value: organisation.id, label: organisation.name })),
  ]
  return (
    <>
      <SelectField
        label="Role"
        name="role"
        value={form.role}
        options={STAFF_ROLE_OPTIONS}
        disabled={locked}
        error={errors.role}
        hint={roleHint}
        onChange={onChange}
      />
      <SelectField
        label="Organisation"
        name="organisation"
        value={form.organisation ?? ''}
        options={organisationOptions}
        error={errors.organisation}
        hint={
          form.role === 'staff'
            ? 'Organisation staff see only the valleys of their organisation.'
            : 'Administrators and officers see all valleys.'
        }
        onChange={onChange}
      />
    </>
  )
}

RoleFields.propTypes = {
  form: PropTypes.shape({
    role: PropTypes.string.isRequired,
    organisation: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
  }).isRequired,
  organisations: PropTypes.arrayOf(organisationShape).isRequired,
  errors: PropTypes.objectOf(PropTypes.string).isRequired,
  onChange: PropTypes.func.isRequired,
  roleHint: PropTypes.string,
  locked: PropTypes.bool,
}
