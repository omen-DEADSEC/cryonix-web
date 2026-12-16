// Text and facts for the public page (AC-01). Every fact about a past event has its source,
// so the team can check it before a demo. Project facts come from the FYP report and design docs.

export const NAV_LINKS = [
  { id: 'problem', label: 'Why' },
  { id: 'how', label: 'How it works' },
  { id: 'valleys', label: 'Pilot valleys' },
  { id: 'alerts', label: 'Alerts' },
  { id: 'faq', label: 'FAQ' },
]

export const STATS = [
  { value: 4, label: 'pilot corridors in Ghizer and Chitral' },
  { value: 8, label: 'villages in the first pilot' },
  { value: 5, label: 'steps from satellite image to household alert' },
  { value: 3, label: 'alert channels, with or without mobile network' },
]

// Past glacial floods in the pilot corridors.
export const EVENTS = [
  {
    year: '2018',
    date: '17 July 2018',
    place: 'Badswat, Ishkoman valley',
    title: 'Debris flow dams the Immit River',
    text: 'A glacial debris flow buried homes in Badswat and Bilhanz and blocked the river, forming a lake that cut off road access to upstream villages. Nearly 1,000 residents were moved to higher ground.',
    sources: [
      { label: 'Dawn', url: 'https://www.dawn.com/news/1425431' },
      {
        label: 'AGU Landslide Blog',
        url: 'https://blogs.agu.org/landslideblog/2018/07/19/ishkoman-1/',
      },
    ],
  },
  {
    year: '2019',
    date: '7 July 2019',
    place: 'Golen valley, Chitral',
    title: 'Five bridges and a power station hit',
    text: 'An outburst flood washed away five bridges and the valley road and shut the 108 MW Golen Gol hydropower station. More than 3,000 people were stranded for days.',
    sources: [
      { label: 'Express Tribune', url: 'https://tribune.com.pk/story/2008690/entertainment' },
      { label: 'Dawn', url: 'https://www.dawn.com/news/1493552' },
    ],
  },
  {
    year: '2020',
    date: 'July 2020',
    place: 'Golen valley, Chitral',
    title: 'The same valley floods again',
    text: 'A second outburst flood swept away four suspension bridges, a small hydropower station, a mosque and 18 houses, one year after the last one.',
    sources: [{ label: 'Dawn', url: 'https://www.dawn.com/news/1568889' }],
  },
  {
    year: '2025',
    date: '22 August 2025',
    place: 'Tildas and Rawshan, Gupis',
    title: 'A shepherd’s phone call saves lives',
    text: 'A night-time outburst flood blocked the Ghizer River for hours. A shepherd near the glacier phoned the villages in time; about 200 people were rescued, but 65 households in Tildas lost their homes.',
    sources: [
      { label: 'Dawn', url: 'https://www.dawn.com/news/1935018' },
      {
        label: 'Geo News',
        url: 'https://www.geo.tv/latest/619883-glacier-burst-wreaks-havoc-in-gbs-ghizer-creating-artificial-lake',
      },
    ],
  },
]

export const STEPS = [
  {
    key: 'watch',
    module: 'M1',
    title: 'Watch every lake',
    short: 'Satellites',
    text: 'Free Sentinel-2 optical and Sentinel-1 radar images are checked at every pass. Radar sees through cloud. Deep-learning models (a U-Net baseline and geospatial foundation models) draw each lake’s outline and track how fast it grows.',
    points: [
      'Sentinel-1 radar and Sentinel-2 optical images',
      'Lake outlines drawn by deep learning',
      'Growth compared with Advisory, Watch and Warning levels',
    ],
  },
  {
    key: 'flood',
    module: 'M2',
    title: 'Model the flood',
    short: 'Flood paths',
    text: 'For each lake that could burst, two-dimensional flood models estimate where the water and debris would go, how deep it would be and when it would reach each village.',
    points: [
      '2D flood and debris-flow scenarios',
      'Arrival time for every village',
      'Checks where the river could be blocked',
    ],
  },
  {
    key: 'exposure',
    module: 'M3',
    title: 'Count who is at risk',
    short: 'Exposure',
    text: 'Building footprints and population maps show which homes, schools, roads and bridges are inside each flood path.',
    points: [
      'Open building footprints and OpenStreetMap',
      'Population estimates per household',
      'Roads, bridges and services at risk',
    ],
  },
  {
    key: 'routes',
    module: 'M4',
    title: 'Plan a safe route',
    short: 'Routes',
    text: 'Each household gets a walking route and an assembly point it can reach before the water does, plus a second route in case the first is cut. Shelters are sized to international humanitarian standards.',
    points: [
      'Time left to reach safety, per household',
      'Fewest assembly points that cover everyone',
      'Primary and alternative route',
    ],
  },
  {
    key: 'alert',
    module: 'M5',
    title: 'Deliver the alert',
    short: 'Alerts',
    text: 'An authority officer reviews the situation and approves the alert; a second person confirms it. Cryonix then delivers it on three channels, so it reaches villages even when the mobile network is down.',
    points: [
      'Watch, Warning and Evacuate levels',
      'Two-person approval by the authorities',
      'Delivered on three independent channels',
    ],
  },
]

// Pilot corridors on the satellite map. Points are the main town or site of each corridor
// (sources: Wikipedia pages for Gupis, Ishkoman Valley, Booni and Golen Gol Hydropower Project).
export const AREAS = [
  {
    id: 'gupis',
    valley: 'Ghizer',
    name: 'Gupis – Tildas – Rawshan',
    villages: ['Gupis', 'Tildas', 'Rawshan'],
    lngLat: [73.4446, 36.2297],
    note: 'Tildas and Rawshan were hit by an outburst flood in August 2025.',
  },
  {
    id: 'ishkoman',
    valley: 'Ghizer',
    name: 'Ishkoman – Immit – Badswat',
    villages: ['Ishkoman', 'Immit', 'Badswat'],
    lngLat: [73.8502, 36.5164],
    note: 'Badswat was buried by a glacial debris flow in July 2018.',
  },
  {
    id: 'golen',
    valley: 'Chitral',
    name: 'Golen Gol',
    villages: ['Golen'],
    lngLat: [72.0143, 35.9212],
    note: 'Golen valley has seen outburst floods in 2019 and 2020.',
  },
  {
    id: 'booni',
    valley: 'Chitral',
    name: 'Booni Gol',
    villages: ['Booni'],
    lngLat: [72.2597, 36.2728],
    note: 'Booni is the headquarters of Upper Chitral.',
  },
]

export const IMAGERY_YEARS = ['2018', '2019', '2020', '2021', '2022', '2023', '2024']

export const CHANNELS = [
  {
    key: 'mobile',
    title: 'Phones',
    text: 'SMS, voice calls and the Cryonix app with an offline map and route card.',
    needsNetwork: true,
  },
  {
    key: 'radio',
    title: 'Village radio',
    text: 'A long-range LoRa radio network sets off sirens and mosque speakers. It needs no mobile signal.',
    needsNetwork: false,
  },
  {
    key: 'people',
    title: 'Volunteers',
    text: 'Village volunteers and committees go door to door, with printed route cards for every household.',
    needsNetwork: false,
  },
]

export const AUDIENCES = [
  {
    title: 'Authorities',
    text: 'GB-DMA, PDMA and NDMA officers see lake changes, flood scenarios and people at risk, and approve every alert.',
  },
  {
    title: 'Organisations',
    text: 'Partners such as AKAH plan shelters, stockpiles and volunteer work for the valleys they serve.',
  },
  {
    title: 'Communities',
    text: 'Households get their own route and assembly point, and alerts they can trust, in the mobile app.',
  },
]

export const FAQS = [
  {
    q: 'Is Cryonix an official warning service?',
    a: 'No. Official warnings come only from the authorities. Cryonix gives them information and helps deliver their alerts; it does not issue warnings on its own.',
  },
  {
    q: 'Who can use Cryonix?',
    a: 'Staff of disaster management authorities and partner organisations sign in on the web with an account approved by an administrator. Community members sign up in the Android app with their phone number and village.',
  },
  {
    q: 'Does it work without mobile signal or internet?',
    a: 'Yes, for alerts. Besides phones, alerts go through a village radio network that sets off sirens and mosque speakers, and through volunteers. The app keeps the household’s route and map offline.',
  },
  {
    q: 'Where does the satellite data come from?',
    a: 'From the free European Copernicus Sentinel-1 and Sentinel-2 satellites, plus open elevation, building and population data.',
  },
  {
    q: 'Which areas are covered?',
    a: 'The first pilot covers four corridors: Gupis–Tildas–Rawshan and Ishkoman–Immit–Badswat in Gilgit-Baltistan, and Golen Gol and Booni Gol in Chitral.',
  },
  {
    q: 'What happens to my phone number?',
    a: 'It is used only to send you alerts and to sign you in. You agree to this before the number is saved.',
  },
]

// Shown if the API cannot be reached; the API sends the same text (backend/apps/core/public_info.py).
export const OFFICIAL_NOTICE =
  'Official warnings come only from the authorities (GB-DMA, PDMA and NDMA). Cryonix supports them with information; it does not issue warnings on its own. In an emergency, follow the instructions of the authorities and your village committee.'
