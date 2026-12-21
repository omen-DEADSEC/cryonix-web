import { useEffect, useState } from 'react'

import { getAbout } from '../api/accounts'
import AlertChannels from '../components/landing/AlertChannels'
import Audiences from '../components/landing/Audiences'
import CallToAction from '../components/landing/CallToAction'
import Faq from '../components/landing/Faq'
import Footer from '../components/landing/Footer'
import Hero from '../components/landing/Hero'
import HowItWorks from '../components/landing/HowItWorks'
import { OFFICIAL_NOTICE } from '../components/landing/content'
import NavBar from '../components/landing/NavBar'
import PilotValleys from '../components/landing/PilotValleys'
import Stats from '../components/landing/Stats'
import Timeline from '../components/landing/Timeline'

// AC-01 (FC-14): anyone can read what Cryonix is, where it works, and who issues warnings.
// The pilot valleys and the official-warnings notice come from the API (/api/public/about/).
export default function AboutPage() {
  const [about, setAbout] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getAbout()
      .then(setAbout)
      .catch(() => setAbout(null))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="landing">
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <NavBar />
      <main id="main">
        <Hero />
        <Stats />
        <Timeline />
        <HowItWorks />
        <PilotValleys valleys={about?.pilot_valleys} loading={loading} />
        <AlertChannels />
        <Audiences />
        <CallToAction notice={about?.official_warnings_notice ?? OFFICIAL_NOTICE} />
        <Faq />
      </main>
      <Footer />
    </div>
  )
}
