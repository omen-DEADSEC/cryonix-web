import { AUDIENCES } from './content'
import Reveal from './Reveal'
import SectionHeading from './SectionHeading'

export default function Audiences() {
  return (
    <section className="section section--tinted" aria-labelledby="audiences-title">
      <div className="container">
        <SectionHeading
          id="audiences-title"
          eyebrow="Who it is for"
          title="One picture for everyone who keeps the valleys safe"
        />
        <ul className="audiences">
          {AUDIENCES.map((audience, index) => (
            <Reveal as="li" key={audience.title} className="audience" delay={index * 120}>
              <span className="audience__number">0{index + 1}</span>
              <h3 className="audience__title">{audience.title}</h3>
              <p>{audience.text}</p>
            </Reveal>
          ))}
        </ul>
      </div>
    </section>
  )
}
