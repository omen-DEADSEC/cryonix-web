export default function SectionHeading({ id, eyebrow, title, children }) {
  return (
    <header className="section-heading">
      <p className="eyebrow">{eyebrow}</p>
      <h2 id={id} className="section-heading__title">
        {title}
      </h2>
      {children && <p className="section-heading__text">{children}</p>}
    </header>
  )
}
